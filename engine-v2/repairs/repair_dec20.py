#!/usr/bin/env python3
"""Hand repair of 2026-12-20 staged edition (Dec 19 pattern).

Template compose garbled both directions: Bengali-source stories
kept real BN headline/summary but fragment EN (CA01 'Inflation
falls 5', CA04 'There are 4 seats'); English-source stories kept
real EN but fragment BN (CA09 '৩৩টি আহত রয়েছে', CA13 '২৭৯৩টি
স্থাপন রয়েছে', CA17 '১৩৪টি প্লাটুন রয়েছে'). Every repaired line
is written from the good-language side of the staging snapshot,
checked against source bodies in bodies-cache-2026-12-20.json
where staging was thin (CA03 remittance lead figure, CA06/CA18
stipend details, CA07 seat arithmetic, CA08 sabotage claim,
CA09 clash toll, CA12 speaker name, CA22 victims); no invented
figures, names or dates. Duplicate events (CA06/CA18 stipends,
CA09/CA14/CA23 Gopalganj clashes) are each repaired from their
own source text, not merged or dropped. CA25 editorial EN is
kept exactly as staged. Applies to staging app-format data/bn
only; gate then judges the result.

Base dir: argv[1] or $NIRJAS_DEC20_BASE, default this run's
app-format staging dir.
"""
import json
import os
import re
import sys
from pathlib import Path

BASE = Path(sys.argv[1] if len(sys.argv) > 1
            else os.environ.get("NIRJAS_DEC20_BASE")
            or Path(__file__).parent / "app-format")
en = json.loads((BASE / "data-2026-12-20.json").read_text())
bn = json.loads((BASE / "bn-2026-12-20.json").read_text())

# id -> (category or None, en_headline, en_summary, bn_headline,
#        bn_summary, [(en_label, en_value, bn_label, bn_value), ...])
R = {
"CA01": (None,
 "Students' bank deposits fall about 5% in September quarter amid inflation",
 "According to Bangladesh Bank, deposits in students' bank accounts fell by about 5 percent in the September quarter of the current year. Bangladesh Bank launched school banking in 2010 to build saving habits among students and familiarise them with banking services.",
 "শিক্ষার্থীদের ব্যাংক হিসাব: মূল্যস্ফীতির প্রভাব খুদে শিক্ষার্থীদের সঞ্চয়ে",
 "বাংলাদেশ ব্যাংকের তথ্য অনুযায়ী, চলতি বছরের সেপ্টেম্বর প্রান্তিকে শিক্ষার্থীদের ব্যাংক হিসাবে আমানত কমেছে প্রায় ৫ শতাংশ। শিক্ষার্থীদের মধ্যে সঞ্চয়ের অভ্যাস গড়ে তোলা এবং ব্যাংকিং সেবার সঙ্গে পরিচিত করতে ২০১০ সালে স্কুল ব্যাংকিং চালু করে বাংলাদেশ ব্যাংক।",
 [("Fall in student bank deposits in the September quarter?", "About 5 percent", "সেপ্টেম্বর প্রান্তিকে শিক্ষার্থীদের ব্যাংক হিসাবে আমানত কমেছে কত?", "প্রায় ৫ শতাংশ"),
  ("School banking launched in?", "2010", "স্কুল ব্যাংকিং চালু হয়েছে কত সালে?", "২০১০")]),
"CA02": (None,
 "US immigration rate falls to lowest in 72 years",
 "Immigration to the United States has fallen to its lowest level in 72 years, and population growth has dropped to a record low of 0.15 percent, according to the US Census Bureau's 2026 population estimates. Population declined in 17 states and Washington DC over the past year.",
 "যুক্তরাষ্ট্রে অভিবাসনের হার ৭২ বছরের মধ্যে সর্বনিম্ন পর্যায়ে",
 "যুক্তরাষ্ট্রে অভিবাসনের হার ৭২ বছরের মধ্যে সর্বনিম্ন পর্যায়ে নেমেছে, আর দেশটির জনসংখ্যা বৃদ্ধির হার রেকর্ড সর্বনিম্ন ০.১৫ শতাংশে নেমে এসেছে বলে মার্কিন আদমশুমারি ব্যুরোর ২০২৬ সালের জনসংখ্যা প্রাক্কলনে উঠে এসেছে। গত এক বছরে যুক্তরাষ্ট্রের ১৭টি অঙ্গরাজ্য ও ওয়াশিংটন ডিসিতে জনসংখ্যা কমেছে।",
 [("US population growth rate now?", "0.15 percent", "যুক্তরাষ্ট্রে জনসংখ্যা বৃদ্ধির হার এখন কত?", "০.১৫ শতাংশ"),
  ("States where population declined?", "17", "কতটি অঙ্গরাজ্যে জনসংখ্যা কমেছে?", "১৭")]),
"CA03": (None,
 "Remittances rise 67pc in July-November over five years",
 "Bangladesh received $14.41 billion in remittances in the first five months (July-November) of the current fiscal year, up nearly 67 percent from $8.61 billion five years ago. The United Nations says there are currently 304 million international migrants worldwide, including 168 million migrant workers.",
 "পাঁচ বছরে জুলাই-নভেম্বরে রেমিট্যান্স বেড়েছে ৬৭ শতাংশ",
 "চলতি অর্থবছরের প্রথম পাঁচ মাসে (জুলাই-নভেম্বর) বাংলাদেশে রেমিট্যান্স এসেছে ১৪.৪১ বিলিয়ন ডলার, যা পাঁচ বছর আগের ৮.৬১ বিলিয়ন ডলারের তুলনায় প্রায় ৬৭ শতাংশ বেশি। জাতিসংঘ বলছে, বর্তমানে বিশ্বে আন্তর্জাতিক অভিবাসী রয়েছেন ৩০৪ মিলিয়ন, যার মধ্যে অভিবাসী শ্রমিক ১৬৮ মিলিয়ন।",
 [("Remittances in July-November this fiscal year?", "$14.41 billion", "চলতি অর্থবছরের জুলাই-নভেম্বরে রেমিট্যান্স এসেছে কত?", "১৪.৪১ বিলিয়ন ডলার"),
  ("Rise in remittances over five years?", "Nearly 67 percent", "পাঁচ বছরে রেমিট্যান্স বেড়েছে কত?", "প্রায় ৬৭ শতাংশ")]),
"CA04": ("Politics",
 "'Modi is wagging a dead snake's tail': Hasnat Abdullah",
 "Cumilla-4 MP Hasnat Abdullah, referring to banned Awami League president Sheikh Hasina and Indian Prime Minister Narendra Modi, said there is no need to talk about fascists. He spoke on Saturday morning (19 December) at the inauguration of the Harmony Homes old-age home in Anandapur village of Bakshimul union in Burichang upazila of Cumilla, where Cumilla-5 MP Jasim Uddin was also present.",
 "‘মরা সাপের লেজ নাড়াচ্ছেন মোদি’: হাসনাত",
 "নিষিদ্ধ আওয়ামী লীগের সভানেত্রী শেখ হাসিনা ও ভারতের প্রধানমন্ত্রী নরেন্দ্র মোদিকে ইঙ্গিত করে কুমিল্লা-৪ আসনের সংসদ সদস্য হাসনাত আব্দুল্লাহ বলেছেন, ফ্যাসিস্টদের নিয়ে কথা বলার কোনো প্রয়োজন নেই। শনিবার (১৯ ডিসেম্বর) সকালে কুমিল্লার বুড়িচং উপজেলার বাকশিমুল ইউনিয়নের আনন্দপুর গ্রামে হারমনি হোমস বৃদ্ধাশ্রমের উদ্বোধনী অনুষ্ঠানে তিনি এসব কথা বলেন; অনুষ্ঠানে কুমিল্লা-৫ আসনের সংসদ সদস্য জসিম উদ্দিনও উপস্থিত ছিলেন।",
 [("Hasnat Abdullah is MP for which constituency?", "Cumilla-4", "হাসনাত আব্দুল্লাহ কোন আসনের সংসদ সদস্য?", "কুমিল্লা-৪"),
  ("When did he speak?", "19 December", "তিনি কবে এসব কথা বলেছেন?", "১৯ ডিসেম্বর")]),
"CA05": (None,
 "UN adopts resolution supporting Palestinians' right to self-determination",
 "The resolution was adopted on Wednesday with 163 votes in favour, 9 against and 9 abstentions. In an advisory opinion given in July 2024, the court said Israel's continued presence in the occupied Palestinian territory is illegal and the occupation must end immediately.",
 "ফিলিস্তিনিদের আত্মনিয়ন্ত্রণের অধিকারের সমর্থনে জাতিসংঘে প্রস্তাব গৃহীত",
 "বুধবার প্রস্তাবটির পক্ষে ১৬৩টি ভোট পড়ে, বিপক্ষে ভোট দিয়েছে ৯টি দেশ এবং ৯টি দেশ ভোটদান থেকে বিরত ছিল। ২০২৪ সালের জুলাই মাসে দেওয়া পরামর্শমূলক মতামতে আদালত জানিয়েছিল, অধিকৃত ফিলিস্তিনি ভূখণ্ডে ইসরায়েলের অব্যাহত উপস্থিতি বেআইনি এবং অবিলম্বে এই দখলদারিত্বের অবসান ঘটানো প্রয়োজন।",
 [("Votes in favour of the resolution?", "163", "প্রস্তাবটির পক্ষে ভোট পড়েছে কতটি?", "১৬৩"),
  ("Countries voting against?", "9", "বিপক্ষে ভোট দিয়েছে কতটি দেশ?", "৯")]),
"CA06": (None,
 "Nearly 1 crore students to get stipends, launch on 30 December",
 "Education Minister Dr ANM Ehsanul Hoque Milon said all preparations are complete to give stipends to nearly 1 crore students this fiscal year, and Prime Minister Tarique Rahman will formally launch the programme on 30 December. Under the Prime Minister's Education Assistance Trust integrated stipend programme, students from class 6 to class 12 and undergraduate (pass) and equivalent levels will get the stipend, covering 100 percent of female students and 40 percent of male students.",
 "প্রায় ১ কোটি শিক্ষার্থী পাবে উপবৃত্তি, উদ্বোধন ৩০ ডিসেম্বর",
 "শিক্ষামন্ত্রী আ ন ম এহছানুল হক মিলন জানিয়েছেন, চলতি অর্থবছরে প্রায় ১ কোটি শিক্ষার্থীকে উপবৃত্তি দেওয়ার সব প্রস্তুতি সম্পন্ন হয়েছে এবং আগামী ৩০ ডিসেম্বর প্রধানমন্ত্রী তারেক রহমান আনুষ্ঠানিকভাবে এ কার্যক্রমের উদ্বোধন করবেন। প্রধানমন্ত্রীর শিক্ষা সহায়তা ট্রাস্টের সমন্বিত উপবৃত্তি কর্মসূচির আওতায় ৬ষ্ঠ থেকে ১২শ শ্রেণি এবং স্নাতক (পাস) ও সমমান পর্যায়ের শিক্ষার্থীরা এ উপবৃত্তি পাবেন; নারী শিক্ষার্থীদের ১০০ শতাংশ এবং পুরুষ শিক্ষার্থীদের ৪০ শতাংশ উপবৃত্তির আওতায় আসবেন।",
 [("Students to get stipends this fiscal year?", "Nearly 1 crore", "চলতি অর্থবছরে উপবৃত্তি পাবেন কত শিক্ষার্থী?", "প্রায় ১ কোটি"),
  ("Stipend programme launch date?", "30 December", "উপবৃত্তি কার্যক্রমের উদ্বোধন কবে?", "৩০ ডিসেম্বর")]),
"CA07": ("World",
 "Why is the BJP government appointing 5 unelected members to the Kashmir assembly?",
 "The Indian government has appointed 5 unelected members to the assembly of Indian-administered Kashmir by an order of Lieutenant Governor Manoj Sinha, including 3 women from the minority Kashmiri Pandit community. The assembly has 119 seats in total: 24 reserved for Pakistan-controlled areas, 90 filled by election and 5 nominated by the Lieutenant Governor, and a party or alliance needs 48 seats to form the government.",
 "কাশ্মীরের বিধানসভায় কোন উদ্দেশ্যে অনির্বাচিত ৫ সদস্য নিয়োগ দিচ্ছে বিজেপি সরকার",
 "লেফটেন্যান্ট গভর্নর মনোজ সিনহার আদেশে ভারতশাসিত কাশ্মীরের বিধানসভায় ৫ জন অনির্বাচিত সদস্যকে নিয়োগ দিয়েছে ভারত সরকার, যাঁদের মধ্যে সংখ্যালঘু কাশ্মীরি পণ্ডিত সম্প্রদায়ের ৩ নারী রয়েছেন। বিধানসভায় মোট আসন ১১৯টি: পাকিস্তানের নিয়ন্ত্রণাধীন এলাকার জন্য সংরক্ষিত ২৪টি, ভোটে নির্বাচিত হন ৯০ জন এবং লেফটেন্যান্ট গভর্নর মনোনয়ন দেন ৫ জনকে; সরকার গঠনে কোনো দল বা জোটের প্রয়োজন ৪৮টি আসন।",
 [("Unelected members appointed to the Kashmir assembly?", "5", "কাশ্মীরের বিধানসভায় অনির্বাচিত সদস্য নিয়োগ পেয়েছেন কতজন?", "৫"),
  ("Total seats in the Kashmir assembly?", "119", "কাশ্মীরের বিধানসভায় মোট আসন কতটি?", "১১৯")]),
"CA08": (None,
 "Romania claims it foiled several Russian 'sabotage' plots",
 "Romania says it foiled several Russia-coordinated sabotage attempts planned since late November against key military installations, drone and explosives factories and energy infrastructure, including a key NATO air base. More than 1,000 US troops are deployed in Romania under NATO command, and Romania is investing 270 crore dollars to expand the Mihail Kogalniceanu air base.",
 "রাশিয়ার একাধিক ‘অন্তর্ঘাতমূলক নাশকতা’ ঠেকানোর দাবি রোমানিয়ার",
 "রোমানিয়া দাবি করেছে, গত নভেম্বরের শেষ দিক থেকে গুরুত্বপূর্ণ সামরিক স্থাপনা, ড্রোন ও বিস্ফোরক তৈরির কারখানা এবং জ্বালানি অবকাঠামো, এমনকি ন্যাটোর গুরুত্বপূর্ণ একটি বিমানঘাঁটি লক্ষ্য করে পরিকল্পিত রাশিয়ার সমন্বয়ে পরিচালিত একাধিক নাশকতার চেষ্টা ব্যর্থ করে দেওয়া হয়েছে। রোমানিয়ায় ন্যাটো কমান্ডের অধীনে ১,০০০-এর বেশি মার্কিন সেনা মোতায়েন আছে, আর মিহাইল কোগালনিচেনু বিমানঘাঁটির সম্প্রসারণে ২৭০ কোটি ডলার বিনিয়োগ করছে রোমানিয়া।",
 [("US troops deployed in Romania under NATO command?", "More than 1,000", "রোমানিয়ায় ন্যাটো কমান্ডের অধীনে মার্কিন সেনা মোতায়েন আছেন কত?", "১,০০০-এর বেশি"),
  ("Romania's investment to expand the air base?", "270 crore dollars", "বিমানঘাঁটি সম্প্রসারণে রোমানিয়ার বিনিয়োগ কত?", "২৭০ কোটি ডলার")]),
"CA09": (None,
 "Clashes in Gopalganj: 5 Killed, Over 50 Injured",
 "5 activists of the banned Awami League and its affiliated organisations were reportedly killed in clashes with law enforcement agencies in the Charprosannadi and Boroitola areas of Muksudpur upazila in Gopalganj, and about 50 others were injured. At Muksudpur hospital, 33 injured people received treatment before being referred to other hospitals.",
 "গোপালগঞ্জে সংঘর্ষে নিহত ৫, আহত প্রায় ৫০",
 "গোপালগঞ্জের মুকসুদপুর উপজেলার চরপ্রসন্নদী ও বড়ইতলা এলাকায় আইনশৃঙ্খলা বাহিনীর সঙ্গে সংঘর্ষে নিষিদ্ধ আওয়ামী লীগ ও এর অঙ্গসংগঠনের ৫ কর্মী নিহত হয়েছেন বলে জানা গেছে, আহত হয়েছেন প্রায় ৫০ জন। মুকসুদপুর হাসপাতালে ৩৩ জন আহত ব্যক্তি চিকিৎসা নিয়েছেন, পরে তাঁদের অন্য হাসপাতালে পাঠানো হয়েছে।",
 [("Killed in the Gopalganj clashes?", "5", "গোপালগঞ্জে সংঘর্ষে নিহত হয়েছেন কতজন?", "৫"),
  ("Injured treated at Muksudpur hospital?", "33", "মুকসুদপুর হাসপাতালে চিকিৎসা নিয়েছেন কতজন আহত?", "৩৩")]),
"CA10": (None,
 "DU Arts, Law and Social Sciences unit admission test held",
 "The admission test for the Arts, Law and Social Sciences unit of Dhaka University's undergraduate programme for the 2026-2027 academic year has been held. About 34 students are competing for each seat.",
 "ঢাবির কলা, আইন ও সামাজিক বিজ্ঞান ইউনিটের ভর্তি পরীক্ষা অনুষ্ঠিত",
 "ঢাকা বিশ্ববিদ্যালয়ের (ঢাবি) ২০২৬-২০২৭ শিক্ষাবর্ষে প্রথম বর্ষ আন্ডারগ্র্যাজুয়েট প্রোগ্রামের কলা, আইন ও সামাজিক বিজ্ঞান ইউনিটের ভর্তি পরীক্ষা অনুষ্ঠিত হয়েছে। সে হিসাবে প্রতি আসনের বিপরীতে প্রতিদ্বন্দ্বিতা করছেন প্রায় ৩৪ জন শিক্ষার্থী।",
 [("Students competing per seat?", "About 34", "প্রতি আসনের বিপরীতে প্রতিদ্বন্দ্বিতা করছেন কত শিক্ষার্থী?", "প্রায় ৩৪"),
  ("Admission test academic year?", "2026-2027", "ভর্তি পরীক্ষা কোন শিক্ষাবর্ষের?", "২০২৬-২০২৭")]),
"CA11": (None,
 "US preparing for military operation in Cuba",
 "According to a CNN analysis, traffic of US military cargo aircraft C-130 and C-17 at the Guantanamo Bay military base in Cuba has increased over the past three months. Cuba's National Assembly warned on Thursday (17 December) that any imperialist military operation against the country would be answered with full force.",
 "কিউবায় সামরিক অভিযানের প্রস্তুতি নিচ্ছে যুক্তরাষ্ট্র",
 "সিএনএনের বিশ্লেষণ অনুযায়ী, গত তিন মাসে কিউবার গুয়ানতানামো বে সামরিক ঘাঁটিতে যুক্তরাষ্ট্রের সামরিক কার্গো বিমান সি-১৩০ ও সি-১৭-এর যাতায়াত বেড়েছে। বৃহস্পতিবার (১৭ ডিসেম্বর) কিউবার জাতীয় পরিষদ হুঁশিয়ারি দিয়ে বলেছে, দেশটির বিরুদ্ধে সাম্রাজ্যবাদী কোনো সামরিক অভিযান চালানো হলে সর্বশক্তি দিয়ে তার জবাব দেওয়া হবে।",
 [("US cargo aircraft seen more at Guantanamo Bay?", "C-130 and C-17", "গুয়ানতানামো বে ঘাঁটিতে কোন মার্কিন কার্গো বিমানের যাতায়াত বেড়েছে?", "সি-১৩০ ও সি-১৭"),
  ("Cuba's National Assembly warned on?", "17 December", "কিউবার জাতীয় পরিষদ হুঁশিয়ারি দিয়েছে কবে?", "১৭ ডিসেম্বর")]),
"CA12": (None,
 "Government has moved away from promises made to the people: Rafiqul Islam Khan",
 "Jamaat leader Rafiqul Islam Khan MP said the government has broken its promises to the people, cancelling key reforms despite about 70 percent voting 'yes' in the referendum. He said more than 1,500 people gave their lives in the July revolution and 30 to 40 thousand people were injured and maimed.",
 "সরকার জনগণের কাছে দেওয়া প্রতিশ্রুতি থেকে সরে এসেছে",
 "জামায়াতের সহকারী সেক্রেটারি জেনারেল রফিকুল ইসলাম খান এমপি বলেছেন, সরকার জনগণের কাছে দেওয়া প্রতিশ্রুতি থেকে সরে এসেছে; গণভোটে প্রায় ৭০ শতাংশ মানুষ ‘হ্যাঁ’ ভোট দিলেও সরকার গুম-খুনবিষয়ক অধ্যাদেশ, স্বাধীন মানবাধিকার কমিশন ও স্বাধীন পুলিশ কমিশনসহ গুরুত্বপূর্ণ সংস্কার উদ্যোগ বাতিল করেছে। তিনি বলেন, জুলাই বিপ্লবে ১,৫০০-এর বেশি মানুষ জীবন দিয়েছেন এবং ৩০ থেকে ৪০ হাজার মানুষ আহত ও পঙ্গু হয়েছেন।",
 [("'Yes' votes in the referendum?", "About 70 percent", "গণভোটে ‘হ্যাঁ’ ভোট দিয়েছেন কত শতাংশ মানুষ?", "প্রায় ৭০ শতাংশ"),
  ("Injured and maimed in the July revolution?", "30 to 40 thousand", "জুলাই বিপ্লবে আহত ও পঙ্গু হয়েছেন কত মানুষ?", "৩০ থেকে ৪০ হাজার")]),
"CA13": (None,
 "Bangladesh, Haiti sign agreement to facilitate deployment of Gang Suppression Force",
 "Bangladesh and Haiti have signed a Status of Forces Agreement establishing a legal framework for the deployment and operations of the Gang Suppression Force (GSF) in Haiti, facilitating the participation of more than 1,500 personnel from the Bangladesh Armed Forces and Police. In 2025, the UN Security Council, through Resolution 2793, authorised the establishment of the GSF to help address escalating gang violence in Haiti.",
 "হাইতিতে গ্যাং দমন বাহিনী মোতায়েনে বাংলাদেশ-হাইতি চুক্তি",
 "হাইতিতে গ্যাং দমন বাহিনীর (জিএসএফ) মোতায়েন ও কার্যক্রমের আইনি কাঠামো গড়তে স্ট্যাটাস অব ফোর্সেস চুক্তি সই করেছে বাংলাদেশ ও হাইতি, যার ফলে বাংলাদেশ সশস্ত্র বাহিনী ও পুলিশের ১,৫০০-এর বেশি সদস্যের অংশগ্রহণ সহজ হবে। হাইতিতে বাড়তে থাকা গ্যাং সহিংসতা মোকাবিলায় ২০২৫ সালে জাতিসংঘ নিরাপত্তা পরিষদ ২৭৯৩ নম্বর প্রস্তাবের মাধ্যমে জিএসএফ গঠনের অনুমোদন দেয়।",
 [("Bangladeshi personnel whose participation is facilitated?", "More than 1,500", "বাংলাদেশের কত সদস্যের অংশগ্রহণ সহজ হবে?", "১,৫০০-এর বেশি"),
  ("UN Security Council resolution authorising the GSF?", "2793", "জিএসএফ গঠনের অনুমোদন দেওয়া নিরাপত্তা পরিষদের প্রস্তাবের নম্বর কত?", "২৭৯৩")]),
"CA14": (None,
 "Death toll rises to 4 as law enforcement agencies clash with activities-banned Awami League in Gopalganj, Madaripur",
 "The death toll rose to 4 in clashes between law enforcement agencies and the activities-banned Awami League in Gopalganj and Madaripur. 21 injured people from two places were admitted to the 250-Bed General Hospital in Gopalganj, while 20 people were admitted to Gopalganj Medical College Hospital, the majority of them shot.",
 "গোপালগঞ্জ-মাদারীপুরে সংঘর্ষে মৃত্যু বেড়ে ৪",
 "গোপালগঞ্জ ও মাদারীপুরে আইনশৃঙ্খলা বাহিনীর সঙ্গে কার্যক্রম-নিষিদ্ধ আওয়ামী লীগের সংঘর্ষে মৃত্যু বেড়ে ৪ জনে দাঁড়িয়েছে। দুই জায়গা থেকে আহত ২১ জনকে গোপালগঞ্জের ২৫০ শয্যার জেনারেল হাসপাতালে ভর্তি করা হয়েছে, আর গোপালগঞ্জ মেডিকেল কলেজ হাসপাতালে ভর্তি হয়েছেন ২০ জন, যাঁদের বেশিরভাগই গুলিবিদ্ধ।",
 [("Death toll in the Gopalganj-Madaripur clashes?", "4", "গোপালগঞ্জ-মাদারীপুরে সংঘর্ষে মৃত্যু কতজনের?", "৪"),
  ("Injured admitted to the 250-Bed General Hospital?", "21", "২৫০ শয্যার জেনারেল হাসপাতালে ভর্তি হয়েছেন কতজন আহত?", "২১")]),
"CA15": ("World",
 "Sicily offers young people 500 euros a month to stay on the island",
 "A proposal has been passed to pay 500 euros (535 dollars, about 67,000 taka) a month to young people who decide to stay and live in Sicily, Italy, instead of leaving the island. The allowance, known as 'stay income', will go to islanders aged 18 to 25, though the regional authorities have approved only 10 lakh euros for the pilot initiative.",
 "নৈসর্গিক দ্বীপটি ছেড়ে না গেলে মাসে অর্ধলাখের বেশি ভাতা পাবেন তরুণেরা",
 "ইতালির দ্বীপ সিসিলি ছেড়ে না গিয়ে সেখানেই বসবাসের সিদ্ধান্ত নেওয়া তরুণদের প্রতি মাসে ৫০০ ইউরো (৫৩৫ ডলার, প্রায় ৬৭,০০০ টাকা) ভাতা দেওয়ার একটি প্রস্তাব পাস করা হয়েছে। ‘থেকে যাওয়ার আয়’ নামে পরিচিত এ ভাতা পাবেন দ্বীপটির ১৮ থেকে ২৫ বছর বয়সী তরুণেরা, তবে আঞ্চলিক কর্তৃপক্ষ এ পরীক্ষামূলক উদ্যোগের জন্য মাত্র ১০ লাখ ইউরো অনুমোদন করেছে।",
 [("Monthly allowance for staying in Sicily?", "500 euros", "সিসিলিতে থেকে গেলে মাসে ভাতা কত?", "৫০০ ইউরো"),
  ("Age group eligible for the allowance?", "18 to 25 years", "কোন বয়সী তরুণেরা এ ভাতা পাবেন?", "১৮ থেকে ২৫ বছর")]),
"CA16": (None,
 "New law defines human trafficking, migrant smuggling as separate crimes: Home Secretary",
 "Senior Secretary of the Ministry of Home Affairs Manzur Morshed Chowdhury said the newly enacted law to curb human trafficking and migrant smuggling contains explicit provisions against passport and visa forgery, fraud, organised crime syndicates and facilitation of smuggling. He was speaking at the inauguration of a capacity-building training programme organised for 300 Criminal Investigation Department (CID) officers from across all districts.",
 "মানবপাচার ও অভিবাসী চোরাচালান আলাদা অপরাধ: স্বরাষ্ট্র সচিব",
 "স্বরাষ্ট্র মন্ত্রণালয়ের সিনিয়র সচিব মনজুর মোর্শেদ চৌধুরী বলেছেন, মানবপাচার ও অভিবাসী চোরাচালান রোধে প্রণীত নতুন আইনে পাসপোর্ট ও ভিসা জালিয়াতি, প্রতারণা, সংগঠিত অপরাধী চক্র এবং চোরাচালানে সহায়তার বিরুদ্ধে স্পষ্ট বিধান রয়েছে। সব জেলা থেকে আসা ৩০০ জন অপরাধ তদন্ত বিভাগের (সিআইডি) কর্মকর্তার জন্য আয়োজিত সক্ষমতা বৃদ্ধির প্রশিক্ষণ কর্মসূচির উদ্বোধনে তিনি এসব কথা বলেন।",
 [("CID officers in the training programme?", "300", "প্রশিক্ষণ কর্মসূচিতে সিআইডি কর্মকর্তা কতজন?", "৩০০"),
  ("The new law has provisions against what?", "Passport and visa forgery, fraud and organised crime syndicates", "নতুন আইনে কিসের বিরুদ্ধে বিধান রয়েছে?", "পাসপোর্ট ও ভিসা জালিয়াতি, প্রতারণা ও সংগঠিত অপরাধী চক্র")]),
"CA17": (None,
 "134 BGB platoons deployed in Dhaka, 8 other districts",
 "A total of 134 platoons of Border Guard Bangladesh (BGB) have been deployed in Dhaka and eight other districts to maintain law and order, ensure public security and prevent any untoward situation. Of the total, 81 platoons were deployed in Gopalganj and 10 in Savar and Ashulia of Dhaka.",
 "ঢাকাসহ নয় জেলায় বিজিবির ১৩৪ প্লাটুন মোতায়েন",
 "আইনশৃঙ্খলা রক্ষা, জননিরাপত্তা নিশ্চিত করা ও যেকোনো অনাকাঙ্ক্ষিত পরিস্থিতি ঠেকাতে ঢাকা ও আরও আট জেলায় বর্ডার গার্ড বাংলাদেশের (বিজিবি) মোট ১৩৪ প্লাটুন মোতায়েন করা হয়েছে। এর মধ্যে শুধু গোপালগঞ্জেই মোতায়েন করা হয়েছে ৮১ প্লাটুন, আর ঢাকার সাভার ও আশুলিয়ায় ১০ প্লাটুন।",
 [("BGB platoons deployed in total?", "134", "বিজিবির মোট কত প্লাটুন মোতায়েন হয়েছে?", "১৩৪"),
  ("Platoons deployed in Gopalganj?", "81", "গোপালগঞ্জে কত প্লাটুন মোতায়েন হয়েছে?", "৮১")]),
"CA18": ("Bangladesh",
 "PM to launch stipends for nearly 1 crore students on 30 Dec",
 "Prime Minister Tarique Rahman will launch stipends for nearly 1 crore students on 30 December, Education Minister ANM Ehsanul Hoque Milon announced at a preparatory meeting on 19 December at the International Mother Language Institute in Dhaka. Mirza Abbas Uddin Ahmed, the prime minister's political adviser and MP for Dhaka-8, said initiatives taken by the Ministry of Education to improve educational standards had started producing results.",
 "প্রায় ১ কোটি শিক্ষার্থীর উপবৃত্তি উদ্বোধন ৩০ ডিসেম্বর",
 "প্রধানমন্ত্রী তারেক রহমান ৩০ ডিসেম্বর প্রায় ১ কোটি শিক্ষার্থীর উপবৃত্তি কার্যক্রমের উদ্বোধন করবেন বলে ঢাকার আন্তর্জাতিক মাতৃভাষা ইনস্টিটিউটে ১৯ ডিসেম্বর প্রস্তুতিমূলক সভায় জানিয়েছেন শিক্ষামন্ত্রী আ ন ম এহছানুল হক মিলন। প্রধানমন্ত্রীর রাজনৈতিক উপদেষ্টা ও ঢাকা-৮ আসনের সংসদ সদস্য মির্জা আব্বাস উদ্দিন আহমেদ বলেছেন, শিক্ষার মানোন্নয়নে শিক্ষা মন্ত্রণালয়ের নেওয়া উদ্যোগের ফল আসতে শুরু করেছে।",
 [("Students to get stipends?", "Nearly 1 crore", "উপবৃত্তি পাবেন কত শিক্ষার্থী?", "প্রায় ১ কোটি"),
  ("Stipend launch date?", "30 December", "উপবৃত্তি কার্যক্রমের উদ্বোধন কবে?", "৩০ ডিসেম্বর")]),
"CA19": (None,
 "Travel ban imposed on Ruma, Rowangchhari and Thanchi in Bandarban amid security concerns",
 "A travel ban has been imposed on Ruma, Rowangchhari and Thanchi upazilas in Bandarban amid security concerns, announced in a public notice signed by Deputy Commissioner and District Magistrate Nazneen Sultana and circulated on 19 December. The move follows an advisory issued on 10 December discouraging tourists from visiting destinations along the Chimbuk-Thanchi route and tourist spots in the three upazilas until further notice.",
 "নিরাপত্তা শঙ্কায় বান্দরবানের রুমা, রোয়াংছড়ি ও থানচিতে ভ্রমণ নিষেধাজ্ঞা",
 "নিরাপত্তা শঙ্কায় বান্দরবানের রুমা, রোয়াংছড়ি ও থানচি উপজেলায় ভ্রমণ নিষেধাজ্ঞা জারি করা হয়েছে; জেলা প্রশাসক ও জেলা ম্যাজিস্ট্রেট নাজনীন সুলতানার সই করা গণবিজ্ঞপ্তিটি ১৯ ডিসেম্বর বিভিন্ন সরকারি দপ্তরে পাঠানো হয়েছে। এর আগে ১০ ডিসেম্বর জারি করা পরামর্শে পরবর্তী নির্দেশ না দেওয়া পর্যন্ত চিম্বুক-থানচি সড়কের পর্যটনকেন্দ্র ও তিন উপজেলার পর্যটনস্থলে না যেতে পর্যটকদের নিরুৎসাহিত করা হয়েছিল।",
 [("Upazilas under the travel ban?", "Three", "ভ্রমণ নিষেধাজ্ঞা জারি হয়েছে কতটি উপজেলায়?", "তিনটি"),
  ("Travel ban notice circulated on?", "19 December", "ভ্রমণ নিষেধাজ্ঞার বিজ্ঞপ্তি পাঠানো হয়েছে কবে?", "১৯ ডিসেম্বর")]),
"CA20": (None,
 "Misinformation harmful to country and nation: Information Commissioner",
 "Information Commissioner Mahfuzur Rahman warned that misinformation is harmful to both the country and the nation, emphasising that the Right to Information (RTI) Act was enacted to strengthen the democratic system rather than to harass anyone. Around 135 countries globally have legal frameworks guaranteeing access to information.",
 "ভুল তথ্য দেশ ও জাতির জন্য ক্ষতিকর: তথ্য কমিশনার",
 "তথ্য কমিশনার মাহফুজুর রহমান সতর্ক করে বলেছেন, ভুল তথ্য দেশ ও জাতি উভয়ের জন্যই ক্ষতিকর; তথ্য অধিকার আইন কাউকে হয়রানি করতে নয়, গণতান্ত্রিক ব্যবস্থা শক্তিশালী করতেই প্রণীত হয়েছে। বিশ্বে প্রায় ১৩৫টি দেশে তথ্য পাওয়ার অধিকার নিশ্চিত করে আইনি কাঠামো রয়েছে।",
 [("Countries with legal frameworks guaranteeing access to information?", "Around 135", "কতটি দেশে তথ্য পাওয়ার অধিকার নিশ্চিত করে আইনি কাঠামো রয়েছে?", "প্রায় ১৩৫"),
  ("Who warned against misinformation?", "Mahfuzur Rahman", "ভুল তথ্যের বিরুদ্ধে সতর্ক করেছেন কে?", "মাহফুজুর রহমান")]),
"CA21": ("Economy & Banking",
 "SOLARIC’s Didar Islam receives CIP (NRB) award for rooftop solar investment",
 "Didar Islam of SOLARIC received the 2027 Commercially Important Person (Non-Resident Bangladeshi), or CIP (NRB), award for his investment in industrial rooftop solar in Bangladesh. The Ministry of Expatriates' Welfare and Overseas Employment selected 87 non-resident Bangladeshis across three categories, and Islam's name appears first in the direct industrial investment category in the government gazette notification dated 15 December 2026.",
 "রুফটপ সৌরবিদ্যুতে বিনিয়োগে সিআইপি (এনআরবি) পুরস্কার পেলেন দিদার ইসলাম",
 "বাংলাদেশে শিল্পখাতে রুফটপ সৌরবিদ্যুতে বিনিয়োগের জন্য ২০২৭ সালের কমার্শিয়ালি ইম্পর্ট্যান্ট পারসন (প্রবাসী বাংলাদেশি) বা সিআইপি (এনআরবি) পুরস্কার পেয়েছেন সোলারিকের দিদার ইসলাম। প্রবাসী কল্যাণ ও বৈদেশিক কর্মসংস্থান মন্ত্রণালয় তিনটি শ্রেণিতে ৮৭ জন প্রবাসী বাংলাদেশিকে নির্বাচিত করেছে, আর ১৫ ডিসেম্বর ২০২৬ তারিখের সরকারি গেজেট বিজ্ঞপ্তিতে সরাসরি শিল্প বিনিয়োগ শ্রেণিতে ইসলামের নাম সবার আগে রয়েছে।",
 [("Non-resident Bangladeshis selected?", "87", "নির্বাচিত প্রবাসী বাংলাদেশি কতজন?", "৮৭"),
  ("CIP (NRB) award year?", "2027", "সিআইপি (এনআরবি) পুরস্কার কোন সালের?", "২০২৭")]),
"CA22": (None,
 "2 women killed in attack at home in Khulna's Paikgachha",
 "2 women were killed in an attack at a home in Paikgachha, Khulna, after attackers entered Kamalika's house late at night and struck her with sharp weapons, killing her on the spot. Her sister-in-law Anushree was critically injured and died while undergoing treatment at Khulna Medical College Hospital after being transferred from Paikgachha Upazila Health Complex.",
 "খুলনার পাইকগাছায় বাড়িতে হামলায় ২ নারী নিহত",
 "খুলনার পাইকগাছায় বাড়িতে হামলায় ২ নারী নিহত হয়েছেন; গভীর রাতে হামলাকারীরা কমলিকার বাড়িতে ঢুকে ধারালো অস্ত্র দিয়ে আঘাত করলে ঘটনাস্থলেই তাঁর মৃত্যু হয়। গুরুতর আহত তাঁর জা অনুশ্রীকে পাইকগাছা উপজেলা স্বাস্থ্য কমপ্লেক্স থেকে খুলনা মেডিকেল কলেজ হাসপাতালে নেওয়ার পর চিকিৎসাধীন অবস্থায় তিনি মারা গেছেন।",
 [("Women killed in the Paikgachha attack?", "2", "পাইকগাছায় হামলায় নারী নিহত হয়েছেন কতজন?", "২"),
  ("Where did the attack take place?", "Paikgachha, Khulna", "হামলাটি কোথায় হয়েছে?", "খুলনার পাইকগাছায়")]),
"CA23": (None,
 "7 killed in clashes over Awami League lockdown",
 "7 people were killed in clashes over the Awami League lockdown: 3 in the Boroitola area of Diganagar union in Muksudpur upazila, 2 at Tekerhat in Rajoir upazila on the Dhaka-Barishal highway, and 2 from Kalkini upazila who died in Dhaka. More than 10 gunshot victims received treatment at Muksudpur Upazila Health Complex.",
 "আ’লীগের লকডাউন ঘিরে সংঘর্ষ, প্রাণ গেল ৭ জনের",
 "আওয়ামী লীগের লকডাউন ঘিরে সংঘর্ষে ৭ জন নিহত হয়েছেন: মুকসুদপুর উপজেলার দিগনগর ইউনিয়নের বড়ইতলা এলাকায় ৩ জন, ঢাকা-বরিশাল মহাসড়কের রাজৈর উপজেলার টেকেরহাটে ২ জন এবং কালকিনি উপজেলার ২ জন ঢাকায় মারা গেছেন। গুলিবিদ্ধ ১০ জনের বেশি ব্যক্তি মুকসুদপুর উপজেলা স্বাস্থ্য কমপ্লেক্সে চিকিৎসা নিয়েছেন।",
 [("Killed in clashes over the lockdown?", "7", "লকডাউন ঘিরে সংঘর্ষে নিহত হয়েছেন কতজন?", "৭"),
  ("Gunshot victims treated at Muksudpur health complex?", "More than 10", "মুকসুদপুর স্বাস্থ্য কমপ্লেক্সে চিকিৎসা নিয়েছেন কতজন গুলিবিদ্ধ?", "১০ জনের বেশি")]),
"CA24": (None,
 "Buet opens 8th International Conference on Chemical Engineering",
 "The 8th International Conference on Chemical Engineering (ICChE 2026) opened at the Bangladesh University of Engineering and Technology (Buet) Council Building on Thursday, 17 December 2026. About 50 international delegates representing institutions outside Bangladesh are expected to attend.",
 "বুয়েটে অষ্টম আন্তর্জাতিক কেমিক্যাল ইঞ্জিনিয়ারিং সম্মেলন শুরু",
 "বাংলাদেশ প্রকৌশল বিশ্ববিদ্যালয়ের (বুয়েট) কাউন্সিল ভবনে বৃহস্পতিবার ১৭ ডিসেম্বর ২০২৬ ৮ম আন্তর্জাতিক কেমিক্যাল ইঞ্জিনিয়ারিং সম্মেলন (আইসিসিএইচই ২০২৬) শুরু হয়েছে। বাংলাদেশের বাইরের প্রতিষ্ঠানের প্রায় ৫০ জন আন্তর্জাতিক প্রতিনিধির এতে অংশ নেওয়ার কথা রয়েছে।",
 [("International delegates expected?", "About 50", "আন্তর্জাতিক প্রতিনিধি অংশ নেবেন কতজন?", "প্রায় ৫০"),
  ("Which edition of the conference?", "8th", "সম্মেলনটি কততম?", "৮ম")]),
"CA25": (None,
 "Restoring local elections must go hand in hand with preventing violence",
 "Opinion: Recently, the Election Commission (EC) unveiled the schedule for the first phase of Union Parishad (UP) elections, with polling set for January 21, 2027.",
 "স্থানীয় নির্বাচন ফেরানোর সঙ্গে সহিংসতা প্রতিরোধও জরুরি",
 "মতামত: নির্বাচন কমিশন সম্প্রতি ইউনিয়ন পরিষদ নির্বাচনের প্রথম ধাপের তফসিল ঘোষণা করেছে, ভোট হবে ২১ জানুয়ারি ২০২৭। স্থানীয় নির্বাচন ফেরানোর পাশাপাশি সহিংসতা প্রতিরোধেও সমান জোর দিতে হবে।",
 [("Where was this opinion published?", "The Daily Star", "মতামতটি কোথায় প্রকাশিত হয়েছে?", "দ্য ডেইলি স্টার"),
  ("Union Parishad polling date?", "21 January 2027", "ইউনিয়ন পরিষদ নির্বাচনের ভোট কবে হবে?", "২১ জানুয়ারি ২০২৭")]),
}

def sentences(text):
    return [s.strip() for s in re.split(r"(?<=[।.])\s+", text) if s.strip()]

for story in en["stories"]:
    sid = story["id"]
    cat, en_head, en_sum, bn_head, bn_sum, kfs = R[sid]
    b = bn["stories"][sid]
    if cat:
        story["category"] = cat
    en_sents, bn_sents = sentences(en_sum), sentences(bn_sum)
    story.update(headline=en_head, summary=en_sum,
                 one_liner=en_sents[0],
                 exam_facts=" ".join(en_sents[1:]) or en_sum,
                 what_happened=en_sents, detail=en_sum,
                 figures="; ".join(k[1] for k in kfs),
                 why_it_matters=f"Key fact to remember: {kfs[0][0]} {kfs[0][1]}.")
    if story.get("sources"):
        story["sources"][0]["headline"] = en_head
    b.update(headline=bn_head, summary=bn_sum, one_liner=bn_sents[0],
             exam_facts=" ".join(bn_sents[1:]) or bn_sum,
             what_happened=bn_sents, detail=bn_sum,
             figures="; ".join(k[3] for k in kfs),
             why_it_matters=f"মূল তথ্য: {kfs[0][2]} {kfs[0][3]}।")
    story["key_facts"] = [{"label": k[0], "value": k[1],
                           "original": en_sum} for k in kfs]
    b["key_facts"] = [{"label": k[2], "value": k[3],
                       "original": bn_sum} for k in kfs]
    # exam_qa: exactly 2, from repaired key facts
    story["exam_qa"] = [{"q": k[0], "a": k[1]} for k in kfs[:2]]
    b["exam_qa"] = [{"q": k[2], "a": k[3]} for k in kfs[:2]]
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
            wp["analytical"]["outline"] = bn_sents
        rev = lm.get("revision") or {}
        if isinstance(rev, dict):
            cards = [{"q": k[2], "a": k[3]} for k in kfs]
            cards.append({"q": "এই খবরটি কোন প্রকাশনায় ছাপা হয়েছে?",
                          "a": src0})
            cards.append({"q": "এই খবরের শিরোনাম কী?",
                          "a": bn_head})
            rev["flashcards"] = cards[:5]
        # Regenerate practice MCQs from repaired key facts (the
        # template ones carried fragment facts and answers that
        # no longer trace after repair). Correct index rotates.
        others = [v for oid, (_, _, _, _, _, ok) in R.items()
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
                "Ajker Patrika", "Amar Desh", "UNB", "RTV Online",
                "Sangbad.Net", "Prothom Alo Bangla", "The Daily Star"]
        cats = ["Bangladesh", "World", "Economy & Banking",
                "Editorial & Opinion", "Politics", "Technology"]
        lm["mcq_practice"] = [
            mcq(kfs[0][2], kfs[0][3], others, 0),
            mcq(kfs[-1][2], kfs[-1][3], others[3:], 1),
            mcq("এই খবরটি কোন প্রকাশনায় ছাপা হয়েছে?", src0,
                [p for p in pubs if p != src0], 2),
            mcq("এই খবরটি কোন বিভাগের?", story["category"],
                [c for c in cats if c != story["category"]], 3),
        ]

(BASE / "data-2026-12-20.json").write_text(
    json.dumps(en, ensure_ascii=False, indent=1))
(BASE / "bn-2026-12-20.json").write_text(
    json.dumps(bn, ensure_ascii=False, indent=1))
print("repaired", len(R), "stories")
