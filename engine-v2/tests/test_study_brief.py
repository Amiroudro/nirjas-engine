"""Offline regression checks for the full reader-facing upgrade."""
import hashlib
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import convert_to_app as convert
import cross_source as cross
import learning_module
import number_context
import step8_questions
from publish_v2 import published_digests
from step1_collect import cluster_articles
import step3_decide as decide
from study_brief import attach, lesson_for, LESSONS


class ReaderContract(unittest.TestCase):
    def setUp(self):
        self.own = 'https://www.paper.test/abc'
        self.title = 'Central bank raises policy rate to 10 percent amid inflation'
        self.story = dict(sources=[dict(url=self.own)], headline=self.title)

    def check(self, title, url='https://other.test/story'):
        attach([self.story], [self.story.copy()], [dict(url=url, title=title)])
        return self.story['study_brief']

    def test_lessons_are_bilingual_and_attributed(self):
        titles = ['UN chief', 'UN peacekeepers', 'ICJ', 'US president uses veto',
                  'House of Lords', 'WHO assembly', 'এডিবি', 'আমদানি শুল্ক',
                  'সুদের হার', 'Treasury bonds', 'COP27 loss and damage']
        self.assertEqual(len(titles), len(LESSONS))
        for title, (_, name, *_) in zip(titles, LESSONS):
            entry = lesson_for(title)
            self.assertEqual(entry['publisher'], name)
            self.assertTrue(entry['url'].startswith('https://'))
            for lang in ('bn', 'en'):
                self.assertTrue(all(entry[lang].values()))
        for title in ('Who knows?', 'US veto at UN Security Council', 'Let us veto the bill'):
            self.assertIsNone(lesson_for(title))

    def test_replacements_cannot_inherit_evidence(self):
        self.check(self.title)
        self.story['sources'] = [dict(url='https://replacement.test/news')]
        stats = attach([self.story], [dict(sources=[dict(url=self.own)])], [])
        self.assertEqual(stats, {'unlinked': 1})
        self.assertNotIn('study_brief', self.story)

    def test_figure_disagreement_and_copy(self):
        report = self.check(self.title.replace('10', '12'))
        self.assertEqual(report['status'], 'conflict')
        self.assertEqual(report['reports'][0]['reason'], 'figures')
        self.assertEqual(self.check(self.title + '!')['status'], 'single-source')
        self.assertEqual(self.check(self.title + ' this month')['reports'][0]['reason'],
                         'shared_figures')

    def test_same_publisher_and_unsafe_links(self):
        title = self.title + ' this month'
        self.assertFalse(self.check(title, 'https://m.en.paper.test/2')['reports'])
        for bad in ('http://other.test/3', 'https://name@another.test/3','https://[bad'):
            self.assertFalse(self.check(title, bad)['reports'])

    def test_distinct_years_and_rounding(self):
        self.assertFalse(cross._figures_near('2025', '2026'))
        self.assertTrue(cross._figures_near('795', '795.19'))
        self.assertFalse(cross._figures_near('5.1', '5.2'))
        self.assertEqual(cross.figures('১০.৫'), {'10.5'})

    def test_negation_in_both_languages(self):
        report = self.check(self.title.replace('raises', 'does not raise'))
        self.assertEqual(report['reports'][0]['reason'], 'negation')
        self.assertEqual(self.check(self.title.replace("raises", "cuts"))["status"], "conflict")
        self.story['headline'] = 'বাংলাদেশ ব্যাংকের নতুন মুদ্রানীতি অনুমোদিত হয়েছে'
        report = self.check('বাংলাদেশ ব্যাংকের নতুন মুদ্রানীতি অনুমোদিত হয়নি')
        self.assertEqual(report['status'], 'conflict')

    def test_inflections_and_pending_acts(self):
        self.assertTrue(decide._contains(decide._norm('বাংলাদেশ ব্যাংকের'), 'বাংলাদেশ ব্যাংক'))
        self.assertFalse(decide._contains(decide._norm('ব্যাংকিং'), 'ব্যাংক'))
        for text in ['অনুমোদিত হয়নি', 'অনুমোদিত হবে', 'অনুমোদনের আবেদন', 'চুক্তিটি স্বাক্ষরিত হবে']:
            self.assertFalse(decide._has_any(decide._norm(text), decide._APPROVAL_VERBS))
        self.assertTrue(decide._has_any(decide._norm('পরিকল্পনা অনুমোদিত হয়েছে'),
                                        decide._APPROVAL_VERBS))

    def test_decimal_and_repeated_sentences(self):
        line = 'বাংলাদেশ ব্যাংকের সুদের হার ১০.৫ শতাংশ।'
        text = line + ' ' + line
        found = decide._verifiable_sentences(text, {'x':{'terms':[('ব্যাংক', True)]}})
        self.assertEqual([s[0] for s in found], [line])

    def test_reordered_headlines_and_contrary_reports(self):
        a = dict(title=self.title, summary='short lead', published='2026-12-12T10:00:00Z')
        b = dict(title='Amid inflation central bank raises policy rate to 10 percent',
                 summary='different text', published='2026-12-12T11:00:00Z')
        self.assertEqual(len(cluster_articles([a,b])), 1)
        for change in [dict(title=self.title.replace('10', '11')),
                       dict(title=self.title.replace('raises', 'cuts')),
                       dict(published='2026-12-16T12:00:00Z')]:
            self.assertEqual(len(cluster_articles([a,{**a, **change}])), 2)

    def test_vocabulary_uses_real_words_and_examples(self):
        sentence = 'A revised tariff was introduced this month.'
        rows = [{'Headword / phrase':w, 'Bangla meaning':'শুল্ক'} for w in ('tariff','tari','Tariff')]
        words, _ = learning_module._build_vocabulary(
            {'headline':'Trade', 'what_happened':[sentence]}, {'vocab_words':rows})
        self.assertEqual([w['word'] for w in words], ['tariff'])
        self.assertEqual(words[0]['example'], sentence)

    def test_compound_amounts_are_not_separate_facts(self):
        sentence = 'বাংলাদেশ থেকে ১ হাজার ৫১৩ কোটি ইউরোর পোশাক আমদানি করেছে ইইউ।'
        for n in ('1', '৫১৩'):
            self.assertTrue(number_context.fragment(sentence, n))
            self.assertIsNone(step8_questions._blank_number_in_quote(sentence, n))
        self.assertFalse(number_context.fragment(sentence, '9.25'))
        self.assertIsNone(number_context.recall_card(sentence, '১ হাজার'))
        self.assertTrue(number_context.fragment('সুদের হার ৯ দশমিক ২৫ শতাংশ।', '৯'))

    def test_grounding_is_whole_number_and_script_aware(self):
        text = 'The committee had 189 members in 2025.'
        self.assertFalse(number_context.supporting_line('89', text))
        self.assertEqual(number_context.supporting_line('১৮৯', text), text)
        self.assertIsNone(number_context.recall_card(text, '89'))
        self.assertIsNone(number_context.recall_card('Total 10, then 10 again.', '10'))
        self.assertEqual(number_context.recall_card('Out of 89, 78 voted.', '89'),
                         {'cloze':'Out of ______, 78 voted.', 'answer':'89'})

    def test_numeric_cloze_must_roundtrip(self):
        mcq = dict(stem='সুদের হার ______ শতাংশ।— শূন্যস্থানে কোন সংখ্যাটি বসবে?',options={'ক':'১০ শতাংশ'},source_quote='সুদের হার ১০ শতাংশ।',
                   why_wrong={'ক':'আগের উত্তর'})
        def answer():
            return convert.build_ca_mcq(1,'CA01',mcq,'C')['_bn']['explanation']
        self.assertIn('সুদের হার ১০ শতাংশ',answer())
        mcq['source_quote']='সুদের হার ১১ শতাংশ।'
        self.assertEqual(answer(),'আগের উত্তর')

    def test_digest_uses_published_bytes_in_both_trees(self):
        with tempfile.TemporaryDirectory() as root:
            live, bundle = [Path(root) / d for d in ('live', 'app')]
            for folder in (live,bundle):
                folder.mkdir()
                for prefix in ('data', 'bn'):
                    (folder / f'{prefix}-today.json').write_bytes((prefix+' বাংলা\n').encode())
            hashes = published_digests(live,bundle,'today')
            self.assertEqual(hashes['bn_sha256'], hashlib.sha256('bn বাংলা\n'.encode()).hexdigest())
            self.assertNotEqual(hashes['sha256'],hashes['bn_sha256'])
            (bundle / 'bn-today.json').write_bytes('bn বাংলা'.encode())
            with self.assertRaises(ValueError):
                published_digests(live,bundle,'today')


if __name__ == '__main__':
    unittest.main()
