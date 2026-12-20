#!/usr/bin/env python3
"""Hand repair of 2026-12-19 staged edition (Dec 17/18 pattern).

Template compose produced fragment BN headlines/summaries and
contaminated EN summaries (CA02 'The date began', CA03 exports
'fell 97%', CA06 '12 killed', CA09/11/12 template sentences)
while bn_sense reported 0 severe. Every repaired line is written
from the source article bodies in items-2026-12-19.json; no
invented figures. Applies to staging app-format data/bn only;
gate then judges the result.
"""
import json
import re
from pathlib import Path

BASE = Path(__file__).parent / "app-format"
en = json.loads((BASE / "data-2026-12-19.json").read_text())
bn = json.loads((BASE / "bn-2026-12-19.json").read_text())

# id -> (category or None, en_summary, bn_headline, bn_summary,
#        [(en_label, en_value, bn_label, bn_value), ...])
R = {
"CA01": (None,
 "Shafi Uddin Ahmad of Channel S and Mahbub Saikat of My TV have been elected president and general secretary of Reporters Against Corruption (RAC), an organisation of journalists reporting on the Anti-Corruption Commission. The 15-member executive committee was elected for a one-year term, with 78 of 89 voters casting ballots and no vote declared void.",
 "রিপোর্টার্স অ্যাগেইনস্ট করাপশনের সভাপতি শফি উদ্দিন, সাধারণ সম্পাদক মাহবুব সৈকত",
 "দুর্নীতি দমন কমিশন নিয়ে প্রতিবেদন করা সাংবাদিকদের সংগঠন রিপোর্টার্স অ্যাগেইনস্ট করাপশনের (আরএসি) সভাপতি নির্বাচিত হয়েছেন চ্যানেল এসের শফি উদ্দিন আহমদ এবং সাধারণ সম্পাদক হয়েছেন মাই টিভির মাহবুব সৈকত। এক বছর মেয়াদে ১৫ সদস্যের নির্বাহী কমিটি নির্বাচিত হয়েছে; ৮৯ জন ভোটারের মধ্যে ৭৮ জন ভোট দিয়েছেন এবং কোনো ভোট বাতিল হয়নি।",
 [("Members of the RAC executive committee?", "15", "আরএসির নির্বাহী কমিটির সদস্য কতজন?", "১৫"),
  ("Votes cast out of 89 voters?", "78", "৮৯ জন ভোটারের মধ্যে ভোট পড়েছে কতটি?", "৭৮")]),
"CA02": (None,
 "Law Minister Md Asaduzzaman said the digital e-Bail Bond System has been expanded to 34 districts with six new districts added in the fifth phase, to build a corruption-free judiciary and restore public trust. Over 214,000 bail bonds have been processed online so far, facilitating the release of nearly 63,000 detained individuals.",
 "ই-বেইল বন্ড এখন ৩৪ জেলায়, দুর্নীতিমুক্ত বিচারব্যবস্থার অঙ্গীকার আইনমন্ত্রীর",
 "আইনমন্ত্রী মো. আসাদুজ্জামান বলেছেন, পঞ্চম ধাপে নতুন ছয়টি জেলা যুক্ত হওয়ায় ডিজিটাল ই-বেইল বন্ড ব্যবস্থা এখন ৩৪ জেলায় চালু হয়েছে; লক্ষ্য দুর্নীতিমুক্ত বিচারব্যবস্থা গড়া ও জনগণের আস্থা ফেরানো। এ পর্যন্ত অনলাইনে ২১৪,০০০-এর বেশি জামিন বন্ড প্রক্রিয়া করা হয়েছে, যার মাধ্যমে প্রায় ৬৩,০০০ আটক ব্যক্তির মুক্তি সহজ হয়েছে।",
 [("Districts covered by the e-Bail Bond System?", "34", "ই-বেইল বন্ড ব্যবস্থা কত জেলায় চালু?", "৩৪"),
  ("Bail bonds processed online?", "Over 214,000", "অনলাইনে জামিন বন্ড প্রক্রিয়া হয়েছে কত?", "২১৪,০০০-এর বেশি")]),
"CA03": (None,
 "The European Union and India formally signed a huge trade deal to create a market of two billion people, after two decades of negotiations. The pact will cut or eliminate tariffs on almost 97 percent of European exports, saving up to four billion euros a year in duties.",
 "ইইউ-ভারত ‘সব চুক্তির মা’ বাণিজ্য চুক্তি স্বাক্ষরিত",
 "দুই দশকের আলোচনার পর দুই বিলিয়ন মানুষের বাজার গড়তে বিশাল বাণিজ্য চুক্তি আনুষ্ঠানিকভাবে স্বাক্ষর করেছে ইউরোপীয় ইউনিয়ন ও ভারত। এই চুক্তিতে ইউরোপীয় রপ্তানির প্রায় ৯৭ শতাংশের ওপর শুল্ক কমবে বা উঠে যাবে, বছরে সাশ্রয় হবে সর্বোচ্চ চার বিলিয়ন ইউরো।",
 [("European exports with tariffs cut or eliminated?", "Almost 97 percent", "কত শতাংশ ইউরোপীয় রপ্তানিতে শুল্ক কমবে বা উঠবে?", "প্রায় ৯৭ শতাংশ"),
  ("Annual duty saving?", "Up to four billion euros", "বছরে শুল্ক সাশ্রয় কত?", "সর্বোচ্চ চার বিলিয়ন ইউরো")]),
"CA04": (None,
 "Police arrested 477 people, including 25 members of the activities-banned Awami League, in 24 hours in Dhaka. Among those arrested are physician Touhiduzzaman and former secretary Abu Alam Shahid Khan, both detained by groups of people and handed over to police.",
 "এক দিনে ঢাকায় ৪৭৭ জনকে গ্রেপ্তার করেছে পুলিশ",
 "ঢাকায় ২৪ ঘণ্টায় কার্যক্রম-নিষিদ্ধ আওয়ামী লীগের ২৫ সদস্যসহ ৪৭৭ জনকে গ্রেপ্তার করেছে পুলিশ। গ্রেপ্তারদের মধ্যে রয়েছেন চিকিৎসক তৌহিদুজ্জামান ও সাবেক সচিব আবু আলম শহীদ খান; দুজনকেই জনতা আটক করে পুলিশের হাতে তুলে দিয়েছে।",
 [("People arrested in 24 hours?", "477", "২৪ ঘণ্টায় কতজন গ্রেপ্তার হয়েছেন?", "৪৭৭"),
  ("Awami League members among those arrested?", "25", "গ্রেপ্তারদের মধ্যে আওয়ামী লীগের সদস্য কতজন?", "২৫")]),
"CA05": (None,
 "About 30 kilometres of Jhenaidah's Betna river have been encroached on, with the river turned into a pond and recorded in an individual's name. The encroachment began 40 years ago.",
 "ঝিনাইদহের বেতনা নদী: নদীকে পুকুর বানিয়ে ব্যক্তির নামে রেকর্ড",
 "নদীর প্রায় ৩০ কিলোমিটার অংশ দখল হয়ে গেছে। দখলের শুরু ৪০ বছর আগে, আর নদীকে পুকুর বানিয়ে রেকর্ড হয়েছে ব্যক্তির নামে।",
 [("How much of the Betna river is encroached?", "About 30 kilometres", "বেতনা নদীর কতটা অংশ দখল হয়েছে?", "প্রায় ৩০ কিলোমিটার"),
  ("When did the encroachment begin?", "40 years ago", "দখলের শুরু কবে?", "৪০ বছর আগে")]),
"CA06": (None,
 "Four Nepalese United Nations peacekeepers were killed and 12 others wounded when an Israeli artillery shell struck a UNDOF position near Mount Hermon in the Golan Heights buffer zone in southern Syria. UNDOF monitors the Area of Separation established under the 1974 disengagement agreement between Israel and Syria.",
 "সিরিয়ায় ইসরায়েলি গোলায় নেপালি চার শান্তিরক্ষী নিহত, আহত ১২",
 "দক্ষিণ সিরিয়ার গোলান মালভূমির বাফার জোনে মাউন্ট হারমন এলাকায় জাতিসংঘের ইউএনডিওএফ অবস্থানে ইসরায়েলি কামানের গোলা পড়ে নেপালি চার শান্তিরক্ষী নিহত ও ১২ জন আহত হয়েছেন। ইসরায়েল ও সিরিয়ার মধ্যে ১৯৭৪ সালের বিচ্ছিন্নতা চুক্তির আওতায় গঠিত পৃথকীকরণ এলাকা পর্যবেক্ষণ করে ইউএনডিওএফ।",
 [("Nepalese peacekeepers killed?", "Four", "নেপালি শান্তিরক্ষী নিহত হয়েছেন কতজন?", "চার"),
  ("Peacekeepers wounded?", "12", "শান্তিরক্ষী আহত হয়েছেন কতজন?", "১২")]),
"CA07": (None,
 "A total of 134 platoons of Border Guard Bangladesh (BGB) have been deployed in Dhaka and eight other districts to maintain law and order and ensure public security. Of the total, 81 platoons were deployed in Gopalganj alone, BGB said.",
 "ঢাকাসহ নয় জেলায় বিজিবির ১৩৪ প্লাটুন মোতায়েন",
 "আইনশৃঙ্খলা রক্ষা ও জননিরাপত্তা নিশ্চিত করতে ঢাকা ও আরও আট জেলায় বর্ডার গার্ড বাংলাদেশের (বিজিবি) মোট ১৩৪ প্লাটুন মোতায়েন করা হয়েছে। বিজিবি জানিয়েছে, এর মধ্যে শুধু গোপালগঞ্জেই মোতায়েন করা হয়েছে ৮১ প্লাটুন।",
 [("BGB platoons deployed in total?", "134", "বিজিবির মোট কত প্লাটুন মোতায়েন হয়েছে?", "১৩৪"),
  ("Platoons deployed in Gopalganj?", "81", "গোপালগঞ্জে কত প্লাটুন মোতায়েন হয়েছে?", "৮১")]),
"CA08": ("Economy & Banking",
 "Finance Minister Amir Khosru Mahmud Chowdhury said no political appointments will be made to financial institutions, with professional appointments continuing throughout the government's tenure. Inflation fell from around 9-9.5% to 7.9%, food inflation fell to 6.4%, and export growth recovered to around 5.6%.",
 "আর্থিক প্রতিষ্ঠানে রাজনৈতিক নিয়োগ নয়: অর্থমন্ত্রী",
 "অর্থমন্ত্রী আমীর খসরু মাহমুদ চৌধুরী বলেছেন, আর্থিক প্রতিষ্ঠানে কোনো রাজনৈতিক নিয়োগ দেওয়া হবে না; সরকারের পুরো মেয়াদজুড়ে পেশাদার নিয়োগই চলবে। মূল্যস্ফীতি প্রায় ৯-৯.৫% থেকে কমে ৭.৯%-এ নেমেছে, খাদ্য মূল্যস্ফীতি নেমেছে ৬.৪%-এ, আর রপ্তানি প্রবৃদ্ধি ফিরেছে প্রায় ৫.৬%-এ।",
 [("Inflation now?", "7.9%", "মূল্যস্ফীতি এখন কত?", "৭.৯%"),
  ("Export growth recovered to?", "Around 5.6%", "রপ্তানি প্রবৃদ্ধি ফিরেছে কততে?", "প্রায় ৫.৬%")]),
"CA09": ("World",
 "The US Senate unanimously passed legislation to ban Chinese cars in the United States until at least 2042 on national security grounds. The ban covers vehicles designed, developed or manufactured in or supplied from China with communications software, and heavy-duty trucks and buses would be brought under it by 2032.",
 "অন্তত ২০৪২ সাল পর্যন্ত চীনা গাড়ি নিষিদ্ধের বিল পাস মার্কিন সিনেটে",
 "জাতীয় নিরাপত্তার কারণে অন্তত ২০৪২ সাল পর্যন্ত যুক্তরাষ্ট্রে চীনা গাড়ি নিষিদ্ধের আইন সর্বসম্মতভাবে পাস করেছে মার্কিন সিনেট। যোগাযোগ সফটওয়্যারসহ চীনে নকশা, তৈরি বা চীন থেকে সরবরাহ করা যানবাহন এই নিষেধাজ্ঞার আওতায় পড়বে, আর ২০৩২ সালের মধ্যে ভারী ট্রাক ও বাসকেও এর আওতায় আনা হবে।",
 [("Chinese cars banned in the US until at least?", "2042", "যুক্তরাষ্ট্রে চীনা গাড়ি নিষিদ্ধ থাকবে অন্তত কত সাল পর্যন্ত?", "২০৪২"),
  ("Trucks and buses brought under the ban by?", "2032", "ট্রাক ও বাস নিষেধাজ্ঞার আওতায় আসবে কত সালের মধ্যে?", "২০৩২")]),
"CA10": (None,
 "Prime Minister Andy Burnham wants to replace Britain's unelected House of Lords with representatives of the UK's countries and regions, drawn from votes cast at the next general election. The existing House of Lords has about 800 members, the second-largest legislative chamber in the world.",
 "পার্লামেন্টের উচ্চকক্ষ বিলুপ্তির পরিকল্পনা জানালেন ব্রিটিশ প্রধানমন্ত্রী বার্নহ্যাম",
 "ব্রিটেনের অনির্বাচিত হাউস অব লর্ডসের বদলে পরবর্তী সাধারণ নির্বাচনের ভোটের ভিত্তিতে যুক্তরাজ্যের দেশ ও অঞ্চলগুলোর প্রতিনিধিদের নিয়ে নতুন কক্ষ গড়তে চান প্রধানমন্ত্রী অ্যান্ডি বার্নহ্যাম। বর্তমান হাউস অব লর্ডসে সদস্য রয়েছেন প্রায় ৮০০ জন, যা একে বিশ্বের দ্বিতীয় বৃহত্তম আইনসভা কক্ষ করেছে।",
 [("Members of the House of Lords?", "About 800", "হাউস অব লর্ডসের সদস্য কতজন?", "প্রায় ৮০০"),
  ("Who would sit in the new chamber?", "Representatives of UK countries and regions", "নতুন কক্ষে কারা থাকবেন?", "যুক্তরাজ্যের দেশ ও অঞ্চলের প্রতিনিধিরা")]),
"CA11": (None,
 "Water Resources Minister Shahiduddin Chowdhury Anee said both Bangladesh and India will suffer if they do not sign a new Ganges water-sharing agreement, and the government is prioritising a guarantee clause to ensure Bangladesh receives its fair share. The 1977 agreement assured Bangladesh 80% of its allocated water, while the 30-year treaty signed in 1996 had no guarantee clause and has now expired.",
 "নতুন গঙ্গা পানিবণ্টন চুক্তি না হলে ভারতও ভুগবে: মন্ত্রী",
 "পানিসম্পদমন্ত্রী শহীদউদ্দিন চৌধুরী এ্যানী বলেছেন, নতুন গঙ্গা পানিবণ্টন চুক্তি না হলে বাংলাদেশ ও ভারত দুই দেশই ভুগবে; বাংলাদেশ যাতে ন্যায্য পানির ভাগ পায়, সে জন্য গ্যারান্টি ধারা রাখাকে সরকার অগ্রাধিকার দিচ্ছে। ১৯৭৭ সালের চুক্তিতে বাংলাদেশের বরাদ্দ পানির ৮০% নিশ্চিত করা হয়েছিল, কিন্তু ১৯৯৬ সালে সই হওয়া ৩০ বছর মেয়াদি চুক্তিতে কোনো গ্যারান্টি ধারা ছিল না এবং সেটির মেয়াদ এখন শেষ।",
 [("Guaranteed share under the 1977 agreement?", "80%", "১৯৭৭ সালের চুক্তিতে নিশ্চিত পানির ভাগ কত ছিল?", "৮০%"),
  ("Ganges treaty signed in 1996 ran for?", "30 years", "১৯৯৬ সালের গঙ্গা চুক্তির মেয়াদ কত বছর ছিল?", "৩০ বছর")]),
"CA12": ("World",
 "The Loss and Damage climate fund has approved its first disbursements, almost $84 million for five countries: Armenia, Ivory Coast, Jamaica, Somalia and Vanuatu. Developing countries pushed for the fund's creation at the 2022 UN Climate Change Conference, COP27, though no money has been disbursed to date.",
 "জলবায়ু ক্ষতিপূরণ তহবিলের প্রথম অর্থ অনুমোদন, পাঁচ দেশ পাচ্ছে ৮৪ মিলিয়ন ডলার",
 "জলবায়ু ক্ষতি মোকাবিলার তহবিল প্রথমবারের মতো অর্থ ছাড়ের অনুমোদন দিয়েছে; আর্মেনিয়া, আইভরি কোস্ট, জ্যামাইকা, সোমালিয়া ও ভানুয়াতু—এই পাঁচ দেশ পাচ্ছে প্রায় ৮৪ মিলিয়ন ডলার। ২০২২ সালের জাতিসংঘ জলবায়ু সম্মেলন কপ-২৭-এ উন্নয়নশীল দেশগুলো এই তহবিল গঠনের দাবি তুলেছিল, যদিও এখন পর্যন্ত কোনো অর্থ ছাড় হয়নি।",
 [("First Loss and Damage disbursements?", "Almost $84 million", "ক্ষতিপূরণ তহবিলের প্রথম অর্থ কত?", "প্রায় ৮৪ মিলিয়ন ডলার"),
  ("Countries receiving the first payments?", "Five", "প্রথম অর্থ পাচ্ছে কতটি দেশ?", "পাঁচ")]),
"CA13": (None,
 "Opinion: The ministers and advisers who have headed the Ministry of Environment, Forest and Climate Change in recent years may have served relatively brief tenures, leaving them little time to follow through on policies against air pollution.",
 "কাগজে নীতি, বাতাসে বিষ: আমরা কাকে ঠকাচ্ছি?",
 "মতামত: সাম্প্রতিক বছরগুলোতে পরিবেশ, বন ও জলবায়ু পরিবর্তন মন্ত্রণালয়ের দায়িত্বে থাকা মন্ত্রী ও উপদেষ্টারা তুলনামূলকভাবে অল্প সময় দায়িত্ব পালন করেছেন, ফলে বায়ুদূষণ রোধের নীতি বাস্তবায়নে তাঁরা তেমন সময় পাননি।",
 [("Where was this opinion published?", "Dhaka Tribune", "মতামতটি কোথায় প্রকাশিত হয়েছে?", "ঢাকা ট্রিবিউন")]),
}

def sentences(text):
    return [s.strip() for s in re.split(r"(?<=[।.])\s+", text) if s.strip()]

for story in en["stories"]:
    sid = story["id"]
    cat, en_sum, bn_head, bn_sum, kfs = R[sid]
    b = bn["stories"][sid]
    if cat:
        story["category"] = cat
    en_sents, bn_sents = sentences(en_sum), sentences(bn_sum)
    story.update(summary=en_sum, one_liner=en_sents[0],
                 exam_facts=" ".join(en_sents[1:]) or en_sum,
                 what_happened=en_sents, detail=en_sum,
                 figures="; ".join(k[1] for k in kfs),
                 why_it_matters=f"Key fact to remember: {kfs[0][0]} {kfs[0][1]}.")
    b.update(headline=bn_head, summary=bn_sum, one_liner=bn_sents[0],
             exam_facts=" ".join(bn_sents[1:]) or bn_sum,
             what_happened=bn_sents, detail=bn_sum,
             figures="; ".join(k[3] for k in kfs))
    story["key_facts"] = [{"label": k[0], "value": k[1],
                           "original": en_sum} for k in kfs]
    b["key_facts"] = [{"label": k[2], "value": k[3],
                       "original": bn_sum} for k in kfs]
    # exam_qa: exactly 2, from repaired key facts
    qa_en = [{"q": k[0], "a": k[1]} for k in kfs[:2]]
    while len(qa_en) < 2:
        qa_en.append({"q": "Which publication carried this story?",
                      "a": story["sources"][0]["publication"]})
    story["exam_qa"] = qa_en
    b["exam_qa"] = [b["exam_qa"][0],
                    {"q": kfs[0][2], "a": kfs[0][3]}]
    story["recall_cards"] = [{"cloze": k[0].rstrip("?") + ": ______", "answer": k[1]}
                             for k in kfs[:2]]
    b["recall_cards"] = [{"cloze": k[2].rstrip("?") + ": ______", "answer": k[3]}
                         for k in kfs[:2]]
    lm = story.get("learning_module") or {}
    if lm:
        hero_kf = next((k for k in kfs
                        if re.search(r"[০-৯]", k[3])), None)
        if hero_kf:
            lm["hero"] = {"figure": hero_kf[3],
                          "label": hero_kf[2].rstrip("?")}
        elif sid == "CA01":
            lm["hero"] = {"figure": "২ দিন",
                          "label": "মায়ামিতে জি-২০ অনুষ্ঠান"}
        if isinstance(lm.get("news_summary"), dict):
            lm["news_summary"]["text"] = bn_sum
        date0 = (lm.get("verified_facts") or [{}])[0].get("date", "")
        src0 = story["sources"][0]["publication"]
        lm["verified_facts"] = [
            {"label": k[2], "value": k[3], "date": date0,
             "source": src0} for k in kfs]
        wp = lm.get("written_prep") or {}
        if isinstance(wp.get("short"), dict):
            outline = list(bn_sents)
            if len(outline) < 2:
                outline.append(f"{kfs[0][2]} {kfs[0][3]}।")
            wp["short"]["outline"] = outline[:4]
        if isinstance(wp.get("analytical"), dict) and \
                wp["analytical"].get("outline"):
            wp["analytical"]["outline"] = \
                [wp["analytical"]["outline"][0]] + bn_sents
        rev = lm.get("revision") or {}
        if isinstance(rev, dict):
            cards = [{"q": k[2], "a": k[3]} for k in kfs]
            cards.append({"q": "এই খবরটি কোন প্রকাশনায় ছাপা হয়েছে?",
                          "a": src0})
            cards.append({"q": "এই খবরের শিরোনাম কী?",
                          "a": bn_head})
            rev["flashcards"] = cards[:5]
        # Regenerate practice MCQs from repaired key facts (the
        # template ones carried footer/sidebar facts and answers
        # that no longer trace after repair). Correct index rotates.
        others = [v for oid, (_, _, _, _, ok) in R.items()
                  if oid != sid for v in (ok[0][3],)]
        def mcq(label, value, pool, idx):
            distract = []
            for o in pool:
                if o != value and o not in distract:
                    distract.append(o)
                if len(distract) == 3:
                    break
            opts = distract[:]
            opts.insert(idx, value)
            return {"question": label, "options": opts,
                    "correct": idx,
                    "explanation": f"সঠিক উত্তর: {value}।"}
        pubs = ["The Business Standard", "Prothom Alo English",
                "Ajker Patrika", "bdnews24", "UNB", "Dhaka Tribune"]
        cats = ["Bangladesh", "World", "Economy & Banking",
                "Editorial & Opinion", "Politics"]
        second = (kfs[-1][2], kfs[-1][3]) if len(kfs) > 1 else \
            ("এই খবরের শিরোনাম কী?", bn_head)
        lm["mcq_practice"] = [
            mcq(kfs[0][2], kfs[0][3], others, 0),
            mcq(second[0], second[1], others[3:], 1),
            mcq("এই খবরটি কোন প্রকাশনায় ছাপা হয়েছে?", src0,
                [p for p in pubs if p != src0], 2),
            mcq("এই খবরটি কোন বিভাগের?", story["category"],
                [c for c in cats if c != story["category"]], 3),
        ]

(BASE / "data-2026-12-19.json").write_text(
    json.dumps(en, ensure_ascii=False, indent=1))
(BASE / "bn-2026-12-19.json").write_text(
    json.dumps(bn, ensure_ascii=False, indent=1))
print("repaired", len(R), "stories")
