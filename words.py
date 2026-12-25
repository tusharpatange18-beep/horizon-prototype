# words.py
# Every sentence on the owner screen in English, Hindi and Marathi, plus helpers that turn
# numbers and dates into text. No calculation happens here: the numbers come from metrics.py.
# Words in {curly brackets} are filled in later with .format(), e.g. "{amount}" -> "₹66.91 lakh".
# The Hindi and Marathi text was written by us and must be checked by a native speaker.

# %% Languages

LANGUAGES = ["en", "hi", "mr"]  # codes used in the app
LANGUAGE_NAMES = {"en": "English", "hi": "हिन्दी", "mr": "मराठी"}


def language_name(code):
    """'hi' -> 'हिन्दी'. Used by the language switch to show names instead of codes."""
    return LANGUAGE_NAMES[code]


# %% Sentences: TEXT[key][language]

TEXT = {
    # Top of the screen
    "title": {"en": "Your business at a glance", "hi": "आपके कारोबार की झलक",
              "mr": "तुमच्या व्यवसायाची झलक"},
    "period": {"en": "Shree Ganesh Polymers · {start} to {end}",
               "hi": "श्री गणेश पॉलिमर्स · {start} से {end} तक",
               "mr": "श्री गणेश पॉलिमर्स · {start} ते {end}"},
    "language_label": {"en": "Language", "hi": "भाषा", "mr": "भाषा"},

    # 1. Money
    "money_heading": {"en": "Your money", "hi": "आपका पैसा", "mr": "तुमचा पैसा"},
    "bank_label": {"en": "Money in the bank", "hi": "बैंक में पैसा", "mr": "बँकेत पैसे"},
    "owed_label": {"en": "Customers owe you", "hi": "ग्राहकों से लेना बाकी",
                   "mr": "ग्राहकांकडून येणे बाकी"},
    "overdue_line": {"en": "{amount} of what customers owe has been unpaid for more than {days} days.",
                     "hi": "ग्राहकों के बकाये में से {amount} {days} दिन से ज़्यादा समय से बकाया है।",
                     "mr": "ग्राहकांच्या थकबाकीपैकी {amount} {days} दिवसांपेक्षा जास्त काळ थकलेले आहे."},

    # 2. Who to call first
    "call_heading": {"en": "Who to call first", "hi": "पहले किसे फ़ोन करें",
                     "mr": "आधी कोणाला फोन करायचा"},
    "call_owes_old": {"en": "Owes you {total} in all, of which {amount} has been unpaid for more than {days} days",
                      "hi": "आपको कुल {total} देना है, जिसमें से {amount} {days} दिन से ज़्यादा समय से बकाया है",
                      "mr": "तुम्हाला एकूण {total} देणे आहे, त्यापैकी {amount} {days} दिवसांपेक्षा जास्त काळ थकलेले आहे"},
    "call_oldest": {"en": "Oldest unpaid bill: {days} days old",
                    "hi": "सबसे पुराना बकाया बिल: {days} दिन पुराना",
                    "mr": "सर्वात जुने थकीत बिल: {days} दिवस जुने"},
    "call_last_paid": {"en": "Last payment: {date}", "hi": "आखिरी भुगतान: {date}",
                       "mr": "शेवटचे पेमेंट: {date}"},
    "call_never_paid": {"en": "No payment from them this year", "hi": "इस साल इनसे कोई भुगतान नहीं आया",
                        "mr": "या वर्षी त्यांच्याकडून एकही पेमेंट आले नाही"},
    "call_still_billing": {"en": "You have sent them {count} more bills since then.",
                           "hi": "उसके बाद भी आपने इन्हें {count} और बिल भेजे हैं।",
                           "mr": "त्यानंतरही तुम्ही त्यांना आणखी {count} बिले पाठवली आहेत."},
    "call_nobody_old": {"en": "No bill has been unpaid for more than {days} days.",
                        "hi": "कोई भी बिल {days} दिन से ज़्यादा समय से बकाया नहीं है।",
                        "mr": "कोणतेही बिल {days} दिवसांपेक्षा जास्त काळ थकलेले नाही."},
    "call_others": {"en": "Others who owe you (no bill unpaid for more than {days} days)",
                    "hi": "बाकी ग्राहक जिनसे पैसा लेना है (कोई बिल {days} दिन से ज़्यादा बकाया नहीं)",
                    "mr": "इतर ग्राहक ज्यांच्याकडून पैसे येणे आहेत (कोणतेही बिल {days} दिवसांपेक्षा जास्त थकलेले नाही)"},
    "col_customer": {"en": "Customer", "hi": "ग्राहक", "mr": "ग्राहक"},
    "col_owes": {"en": "Owes you", "hi": "लेना बाकी", "mr": "येणे बाकी"},
    "col_oldest": {"en": "Oldest bill (days)", "hi": "सबसे पुराना बिल (दिन)", "mr": "सर्वात जुने बिल (दिवस)"},
    "col_last_paid": {"en": "Last payment", "hi": "आखिरी भुगतान", "mr": "शेवटचे पेमेंट"},

    # 3. Can I afford the loan?
    "loan_heading": {"en": "Can I afford the loan?", "hi": "क्या मैं यह लोन चुका पाऊँगा?",
                     "mr": "मला हे कर्ज परवडेल का?"},
    "loan_amount": {"en": "Loan amount (lakh)", "hi": "लोन की रकम (लाख)", "mr": "कर्जाची रक्कम (लाख)"},
    "loan_years": {"en": "Years to repay", "hi": "कितने साल में चुकाना है", "mr": "किती वर्षांत फेडायचे"},
    "loan_rate": {"en": "Interest {rate}% a year (our assumption).",
                  "hi": "ब्याज {rate}% सालाना (हमारा अनुमान)।",
                  "mr": "व्याज वर्षाला {rate}% (आमचा अंदाज)."},
    "emi_label": {"en": "Monthly payment for this loan", "hi": "इस लोन की मासिक किस्त",
                  "mr": "या कर्जाचा मासिक हप्ता"},
    "cash_in_label": {"en": "Your business brings in each month", "hi": "आपका कारोबार हर महीने लाता है",
                      "mr": "तुमचा व्यवसाय दर महिन्याला आणतो"},
    "old_loan_label": {"en": "Old loan payment (average, next 12 months)",
                       "hi": "पुराने लोन की किस्त (अगले 12 महीनों का औसत)",
                       "mr": "जुन्या कर्जाचा हप्ता (पुढील 12 महिन्यांची सरासरी)"},
    "left_label": {"en": "Left each month after both loans", "hi": "दोनों लोन के बाद हर महीने बचेगा",
                   "mr": "दोन्ही कर्जांनंतर दर महिन्याला उरतील"},
    "left_short": {"en": "Not enough: you would be short by {amount} every month.",
                   "hi": "काफ़ी नहीं: हर महीने {amount} कम पड़ेंगे।",
                   "mr": "पुरेसे नाही: दर महिन्याला {amount} कमी पडतील."},
    "left_average_note": {"en": "This is an average over the year. Your bank balance was below zero on {days} days between {first} and {last}.",
                          "hi": "यह पूरे साल का औसत है। {first} से {last} के बीच {days} दिन आपका बैंक बैलेंस शून्य से नीचे था।",
                          "mr": "ही वर्षभराची सरासरी आहे. {first} ते {last} दरम्यान {days} दिवस तुमची बँक शिल्लक शून्याखाली होती."},
    "cash_note": {"en": "Before income tax and the money you take home for yourself.",
                  "hi": "इनकम टैक्स और आपके अपने घर ले जाने वाले पैसे से पहले।",
                  "mr": "आयकर आणि तुम्ही स्वतःसाठी घरी नेलेल्या पैशांच्या आधी."},

    # 4. Why did sales drop in June and July?
    "drop_heading": {"en": "Why did sales drop in June and July?",
                     "hi": "जून और जुलाई में बिक्री क्यों घटी?",
                     "mr": "जून आणि जुलैमध्ये विक्री का घटली?"},
    "drop_facts_intro": {"en": "What your books show:", "hi": "आपके खाते यह दिखाते हैं:",
                         "mr": "तुमच्या हिशोबात हे दिसते:"},
    "drop_fact_months": {"en": "June sales were {june} and July {july}. The other 10 months averaged {usual}.",
                         "hi": "जून में बिक्री {june} और जुलाई में {july} रही। बाकी 10 महीनों का औसत {usual} था।",
                         "mr": "जूनमध्ये विक्री {june} आणि जुलैमध्ये {july} झाली. इतर 10 महिन्यांची सरासरी {usual} होती."},
    "drop_fact_bills": {"en": "You made {june_bills} bills in June and {july_bills} in July. Other months had {low} to {high}.",
                        "hi": "आपने जून में {june_bills} और जुलाई में {july_bills} बिल बनाए। बाकी महीनों में {low} से {high} बिल थे।",
                        "mr": "तुम्ही जूनमध्ये {june_bills} आणि जुलैमध्ये {july_bills} बिले केली. इतर महिन्यांत {low} ते {high} बिले होती."},
    "drop_fact_bills_same": {"en": "You made {count} bills in June and in July, the same as in every other month.",
                             "hi": "आपने जून और जुलाई दोनों में {count} बिल बनाए, बाकी हर महीने जितने ही।",
                             "mr": "तुम्ही जून आणि जुलैमध्ये प्रत्येकी {count} बिले केली, इतर प्रत्येक महिन्याइतकीच."},
    "drop_fact_customers_all": {"en": "All {total} of your customers bought from you in both months, and {less} of them bought less than usual.",
                                "hi": "आपके सभी {total} ग्राहकों ने दोनों महीनों में खरीदा, और उनमें से {less} ने सामान्य से कम खरीदा।",
                                "mr": "तुमच्या सर्व {total} ग्राहकांनी दोन्ही महिन्यांत खरेदी केली, आणि त्यांपैकी {less} जणांनी नेहमीपेक्षा कमी खरेदी केली."},
    "drop_fact_customers": {"en": "{every} of your {total} customers bought from you in both months, but {less} of them bought less than usual.",
                            "hi": "आपके {total} में से {every} ग्राहकों ने दोनों महीनों में खरीदा, लेकिन उनमें से {less} ने सामान्य से कम खरीदा।",
                            "mr": "तुमच्या {total} पैकी {every} ग्राहकांनी दोन्ही महिन्यांत खरेदी केली, पण त्यांपैकी {less} जणांनी नेहमीपेक्षा कमी खरेदी केली."},
    "drop_fact_prices_same": {"en": "Your selling prices did not change all year, so you sold fewer pieces.",
                              "hi": "पूरे साल आपके बिक्री दाम नहीं बदले, यानी कम नग बिके।",
                              "mr": "वर्षभर तुमचे विक्री दर बदलले नाहीत, म्हणजे कमी नग विकले गेले."},
    "drop_fact_prices_changed": {"en": "Prices changed during the year for: {items}.",
                                 "hi": "साल के दौरान इनके दाम बदले: {items}।",
                                 "mr": "वर्षभरात यांचे दर बदलले: {items}."},
    "drop_fact_august": {"en": "Sales came back in August: {august}.",
                         "hi": "अगस्त में बिक्री फिर बढ़ी: {august}।",
                         "mr": "ऑगस्टमध्ये विक्री पुन्हा वाढली: {august}."},
    "drop_chart_alt": {"en": "Monthly sales in lakh: June and July are the lowest months",
                       "hi": "हर महीने की बिक्री लाख में: जून और जुलाई सबसे कम",
                       "mr": "दर महिन्याची विक्री लाखात: जून आणि जुलै सर्वात कमी"},
    "drop_chart_month": {"en": "Month", "hi": "महीना", "mr": "महिना"},
    "drop_chart_sales": {"en": "Sales (lakh)", "hi": "बिक्री (लाख)", "mr": "विक्री (लाख)"},
    "drop_reason_label": {"en": "Your reason, in your own words. We do not guess it for you.",
                          "hi": "आपकी वजह, आपके अपने शब्दों में। हम इसका अंदाज़ा नहीं लगाते।",
                          "mr": "तुमचे कारण, तुमच्या शब्दांत. आम्ही त्याचा अंदाज लावत नाही."},
    "drop_reason_placeholder": {"en": "What happened in June and July?",
                                "hi": "जून और जुलाई में क्या हुआ?",
                                "mr": "जून आणि जुलैमध्ये काय झाले?"},
    "send_reason": {"en": "Send my reason to the lender",
                    "hi": "मेरी वजह लोन देने वाले को भेजें",
                    "mr": "माझे कारण कर्ज देणाऱ्याला पाठवा"},
    "send_reason_off": {"en": "Your reason is not sent.",
                        "hi": "आपकी वजह नहीं भेजी गई है।",
                        "mr": "तुमचे कारण पाठवलेले नाही."},
    "send_reason_check": {"en": "Please check you have not named any customer. Nicknames and names written"
                                " in Hindi or Marathi are not caught.",
                          "hi": "कृपया जाँच लें कि आपने किसी ग्राहक का नाम नहीं लिखा है। उपनाम और हिंदी या"
                                " मराठी में लिखे नाम पकड़े नहीं जाते।",
                          "mr": "कृपया तपासा की तुम्ही कोणत्याही ग्राहकाचे नाव लिहिलेले नाही. टोपणनावे आणि"
                                " हिंदी किंवा मराठीत लिहिलेली नावे पकडली जात नाहीत."},
    "send_reason_blocked": {"en": "Not sent: your text names {names}. Customer names are not shared, so"
                                  " please remove these names. We do not change your words.",
                            "hi": "नहीं भेजा गया: आपके लिखे में {names} का नाम है। ग्राहकों के नाम साझा नहीं हैं,"
                                  " इसलिए कृपया ये नाम हटा दें। हम आपके शब्द नहीं बदलते।",
                            "mr": "पाठवले नाही: तुमच्या लिखाणात {names} हे नाव आहे. ग्राहकांची नावे शेअर केलेली"
                                  " नाहीत, म्हणून कृपया ही नावे काढा. आम्ही तुमचे शब्द बदलत नाही."},
    "send_reason_needs_sales": {"en": "Not sent yet: your reason goes with your sales, so switch on sales"
                                      " sharing below.",
                                "hi": "अभी नहीं भेजा गया: आपकी वजह बिक्री के साथ जाती है, इसलिए नीचे बिक्री"
                                      " साझा करना चालू करें।",
                                "mr": "अजून पाठवले नाही: तुमचे कारण विक्रीसोबत जाते, म्हणून खाली विक्री शेअर"
                                      " करणे चालू करा."},
    "send_reason_empty": {"en": "Nothing to send yet: the box is empty.",
                          "hi": "अभी भेजने को कुछ नहीं: खाना खाली है।",
                          "mr": "अजून पाठवण्यासारखे काही नाही: चौकट रिकामी आहे."},
    "send_reason_exact": {"en": "The lender will see exactly this:",
                          "hi": "लोन देने वाले को ठीक यही दिखेगा:",
                          "mr": "कर्ज देणाऱ्याला नेमके हेच दिसेल:"},

    # 5. What to share
    "share_heading": {"en": "What to share with the lender", "hi": "लोन देने वाले को क्या दिखाना है",
                      "mr": "कर्ज देणाऱ्याला काय दाखवायचे"},
    "share_intro": {"en": "Nothing is shared until you switch it on.",
                    "hi": "जब तक आप चालू नहीं करते, कुछ भी नहीं दिखाया जाता।",
                    "mr": "तुम्ही चालू करेपर्यंत काहीही दाखवले जात नाही."},
    "group_sales": {"en": "Sales", "hi": "बिक्री", "mr": "विक्री"},
    "group_sales_help": {"en": "Sales every month, and your reason for June and July",
                         "hi": "हर महीने की बिक्री, और जून-जुलाई की आपकी वजह",
                         "mr": "दर महिन्याची विक्री, आणि जून-जुलैचे तुमचे कारण"},
    "group_customer_names": {"en": "Customer names", "hi": "ग्राहकों के नाम", "mr": "ग्राहकांची नावे"},
    "group_customer_names_help": {"en": "If off, the lender sees Customer 1, Customer 2 and so on",
                                  "hi": "बंद हो तो लोन देने वाले को ग्राहक 1, ग्राहक 2 जैसे नाम दिखेंगे",
                                  "mr": "बंद असल्यास कर्ज देणाऱ्याला ग्राहक 1, ग्राहक 2 अशी नावे दिसतील"},
    "group_unpaid_invoices": {"en": "Unpaid bills", "hi": "बकाया बिल", "mr": "थकीत बिले"},
    "group_unpaid_invoices_help": {"en": "Who owes you, how much, and for how long; what you owe suppliers",
                                   "hi": "किस पर कितना बकाया है और कब से; आपको सप्लायरों को कितना देना है",
                                   "mr": "कोणाकडे किती थकबाकी आहे आणि कधीपासून; तुम्ही पुरवठादारांना किती देणे आहे"},
    "group_existing_loan": {"en": "Existing loan", "hi": "मौजूदा लोन", "mr": "सध्याचे कर्ज"},
    "group_existing_loan_help": {"en": "What is left on your current loan and what you pay",
                                 "hi": "मौजूदा लोन में कितना बाकी है और आप कितना भरते हैं",
                                 "mr": "सध्याच्या कर्जात किती बाकी आहे आणि तुम्ही किती भरता"},
    "group_costs_profit": {"en": "Costs and profit", "hi": "खर्च और मुनाफ़ा", "mr": "खर्च आणि नफा"},
    "group_costs_profit_help": {"en": "Your costs and the profit they leave",
                                "hi": "आपके खर्च और उनके बाद बचा मुनाफ़ा",
                                "mr": "तुमचे खर्च आणि त्यानंतर उरलेला नफा"},
    "group_bank_balance": {"en": "Bank balance", "hi": "बैंक बैलेंस", "mr": "बँकेतील शिल्लक"},
    "group_bank_balance_help": {"en": "Money in the bank, and the days it went below zero",
                                "hi": "बैंक में पैसा, और जिन दिनों यह शून्य से नीचे गया",
                                "mr": "बँकेतील पैसे, आणि ज्या दिवशी ते शून्याखाली गेले"},

    # Lender requests and the preview (section 5)
    "request_notice": {"en": "The lender has asked you to share something. See 'What to share' below.",
                       "hi": "लोन देने वाले ने आपसे कुछ दिखाने को कहा है। नीचे 'क्या दिखाना है' देखें।",
                       "mr": "कर्ज देणाऱ्याने तुम्हाला काहीतरी दाखवायला सांगितले आहे. खाली 'काय दाखवायचे' पहा."},
    "request_line": {"en": "The lender asks you to share: {group}", "hi": "लोन देने वाला यह माँग रहा है: {group}",
                     "mr": "कर्ज देणारा हे मागत आहे: {group}"},
    "request_share": {"en": "Share it", "hi": "दिखाएँ", "mr": "दाखवा"},
    "request_not_now": {"en": "Not now", "hi": "अभी नहीं", "mr": "आत्ता नाही"},
    "preview_heading": {"en": "Preview: what the lender will see", "hi": "झलक: लोन देने वाले को क्या दिखेगा",
                        "mr": "झलक: कर्ज देणाऱ्याला काय दिसेल"},
    "preview_sees": {"en": "The lender will see:", "hi": "लोन देने वाले को दिखेगा:",
                     "mr": "कर्ज देणाऱ्याला दिसेल:"},
    "preview_not_sees": {"en": "The lender will not see:", "hi": "लोन देने वाले को नहीं दिखेगा:",
                         "mr": "कर्ज देणाऱ्याला दिसणार नाही:"},
    "preview_names_hidden": {"en": "Customer names will show as Customer 1, Customer 2 and so on.",
                             "hi": "ग्राहकों के नाम ग्राहक 1, ग्राहक 2 जैसे दिखेंगे।",
                             "mr": "ग्राहकांची नावे ग्राहक 1, ग्राहक 2 अशी दिसतील."},
    "preview_reason_note": {"en": "Your reason is shown as your own statement, not checked against your books.",
                            "hi": "आपकी वजह आपके अपने बयान के रूप में दिखेगी, खातों से जाँची हुई नहीं।",
                            "mr": "तुमचे कारण तुमचे स्वतःचे विधान म्हणून दिसेल, हिशोबाशी तपासलेले नाही."},

    # 6. Ask a question (the AI assistant). Answers use only figures calculated by code.
    "ai_heading": {"en": "Ask a question", "hi": "सवाल पूछें", "mr": "प्रश्न विचारा"},
    "ai_intro": {"en": "Answers use only figures from your books. Each answer lists its figures and vouchers.",
                 "hi": "जवाब सिर्फ़ आपके खातों के आँकड़ों से बनते हैं। हर जवाब के नीचे उसके आँकड़े और वाउचर दिखते हैं।",
                 "mr": "उत्तरे फक्त तुमच्या हिशोबातील आकड्यांवरून बनतात. प्रत्येक उत्तराखाली त्याचे आकडे आणि व्हाउचर दिसतात."},
    "ai_q_who_owes": {"en": "Who owes me money, and who should I call first?",
                      "hi": "मुझे किसने पैसे देने हैं, और पहले किसे फ़ोन करूँ?",
                      "mr": "मला कोणाकडून पैसे येणे आहे, आणि आधी कोणाला फोन करू?"},
    "ai_q_loan": {"en": "Can I afford a ₹45 lakh machine loan? What would the monthly payment do to my cash?",
                  "hi": "क्या मैं ₹45 लाख का मशीन लोन ले सकता हूँ? मासिक किस्त से मेरे पैसों पर क्या असर होगा?",
                  "mr": "मला ₹45 लाखांचे मशीन कर्ज परवडेल का? मासिक हप्त्याचा माझ्या पैशांवर काय परिणाम होईल?"},
    "ai_q_sales_drop": {"en": "The bank is asking why sales dropped in June and July. What do I tell them?",
                        "hi": "बैंक पूछ रहा है कि जून और जुलाई में बिक्री क्यों घटी। मैं क्या बताऊँ?",
                        "mr": "बँक विचारते आहे की जून आणि जुलैमध्ये विक्री का घटली. मी काय सांगू?"},
    "ai_q_what_to_share": {"en": "What should I share with the lender, and what does it say about me?",
                           "hi": "लोन देने वाले को क्या दिखाऊँ, और उससे मेरे बारे में क्या पता चलता है?",
                           "mr": "कर्ज देणाऱ्याला काय दाखवू, आणि त्यातून माझ्याबद्दल काय कळते?"},
    "ai_type_label": {"en": "Or type your own question", "hi": "या अपना सवाल लिखें", "mr": "किंवा तुमचा प्रश्न लिहा"},
    "ai_ask": {"en": "Ask", "hi": "पूछें", "mr": "विचारा"},
    "ai_kind_ai": {"en": "Written by the AI from the figures below. Check it against them.",
                   "hi": "नीचे के आँकड़ों से AI ने लिखा है। इसे उन आँकड़ों से मिलाकर देखें।",
                   "mr": "खालील आकड्यांवरून AI ने लिहिले आहे. ते त्या आकड्यांशी जुळवून पाहा."},
    "ai_kind_template": {"en": "Fixed answer, built by code from the figures below.",
                         "hi": "तय जवाब, नीचे के आँकड़ों से कोड ने बनाया।",
                         "mr": "ठरलेले उत्तर, खालील आकड्यांवरून कोडने बनवले."},
    "ai_offline": {"en": "The AI is not available right now. The question buttons above work without it.",
                   "hi": "AI अभी उपलब्ध नहीं है। ऊपर के सवाल वाले बटन इसके बिना भी चलते हैं।",
                   "mr": "AI सध्या उपलब्ध नाही. वरची प्रश्नांची बटणे त्याशिवायही चालतात."},
    "ai_offline_limit": {"en": "The AI's usage limit is reached for now. The question buttons above work without it.",
                         "hi": "AI की उपयोग सीमा अभी पूरी हो गई है। ऊपर के सवाल वाले बटन इसके बिना भी चलते हैं।",
                         "mr": "AI ची वापर मर्यादा सध्या संपली आहे. वरची प्रश्नांची बटणे त्याशिवायही चालतात."},
    "ai_note_units": {"en": "The AI's answer used a unit that is not in the figures ({unit}), so this is the fixed answer.",
                      "hi": "AI के जवाब में ऐसी इकाई थी जो आँकड़ों में नहीं है ({unit}), इसलिए यह तय जवाब है।",
                      "mr": "AI च्या उत्तरात आकड्यांमध्ये नसलेले एकक होते ({unit}), म्हणून हे ठरलेले उत्तर आहे."},
    "ai_answer_removed": {"en": "Your choices changed since the last answer, so it was removed. Please ask again.",
                          "hi": "पिछले जवाब के बाद आपकी पसंद बदल गई, इसलिए वह हटा दिया गया। कृपया फिर से पूछें।",
                          "mr": "मागील उत्तरानंतर तुमच्या निवडी बदलल्या, म्हणून ते काढले. कृपया पुन्हा विचारा."},
    "ai_cannot": {"en": "This cannot be answered from the data in your books.",
                  "hi": "इसका जवाब आपके खातों के डेटा से नहीं दिया जा सकता।",
                  "mr": "याचे उत्तर तुमच्या हिशोबातील डेटावरून देता येत नाही."},
    "ai_note_failed": {"en": "The AI could not be reached, so this is the fixed answer.",
                       "hi": "AI से संपर्क नहीं हो पाया, इसलिए यह तय जवाब है।",
                       "mr": "AI शी संपर्क झाला नाही, म्हणून हे ठरलेले उत्तर आहे."},
    "ai_note_limit": {"en": "The AI's usage limit is reached, so this is the fixed answer.",
                      "hi": "AI की उपयोग सीमा पूरी हो गई है, इसलिए यह तय जवाब है।",
                      "mr": "AI ची वापर मर्यादा संपली आहे, म्हणून हे ठरलेले उत्तर आहे."},
    "ai_note_numbers": {"en": "The AI's answer had numbers that are not in the figures ({numbers}), so this is the fixed answer.",
                        "hi": "AI के जवाब में ऐसे अंक थे जो आँकड़ों में नहीं हैं ({numbers}), इसलिए यह तय जवाब है।",
                        "mr": "AI च्या उत्तरात आकड्यांमध्ये नसलेले अंक होते ({numbers}), म्हणून हे ठरलेले उत्तर आहे."},
    "ai_note_digits": {"en": "The AI wrote digits other than 0-9, so this is the fixed answer.",
                       "hi": "AI ने 0-9 के अलावा दूसरे अंक लिखे, इसलिए यह तय जवाब है।",
                       "mr": "AI ने 0-9 शिवाय इतर अंक लिहिले, म्हणून हे ठरलेले उत्तर आहे."},
    "ai_note_empty": {"en": "The AI gave an empty answer, so this is the fixed answer.",
                      "hi": "AI ने खाली जवाब दिया, इसलिए यह तय जवाब है।",
                      "mr": "AI ने रिकामे उत्तर दिले, म्हणून हे ठरलेले उत्तर आहे."},
    "ai_figures": {"en": "Figures from your books (worked out by code)", "hi": "आपके खातों के आँकड़े (कोड से गिने गए)",
                   "mr": "तुमच्या हिशोबातील आकडे (कोडने मोजलेले)"},
    "ai_vouchers": {"en": "Source vouchers", "hi": "स्रोत वाउचर", "mr": "स्रोत व्हाउचर"},
    "ai_col_figure": {"en": "Figure", "hi": "आँकड़ा", "mr": "आकडा"},
    "ai_col_value": {"en": "Value", "hi": "मूल्य", "mr": "मूल्य"},
    "ai_row_overdue": {"en": "Unpaid for more than {days} days", "hi": "{days} दिन से ज़्यादा बाकी",
                       "mr": "{days} दिवसांपेक्षा जास्त बाकी"},
    "ai_row_unpaid": {"en": "unpaid", "hi": "बाकी", "mr": "बाकी"},
    "ai_row_unpaid_old": {"en": "unpaid for more than {days} days", "hi": "{days} दिन से ज़्यादा बाकी",
                          "mr": "{days} दिवसांपेक्षा जास्त बाकी"},
    "ai_row_loan_asked": {"en": "New loan", "hi": "नया लोन", "mr": "नवीन कर्ज"},
    "ai_row_days_below": {"en": "Days the bank was below zero", "hi": "बैंक शून्य से नीचे रहने के दिन",
                          "mr": "बँक शून्याखाली असलेले दिवस"},
    "ai_row_june": {"en": "June sales", "hi": "जून की बिक्री", "mr": "जूनची विक्री"},
    "ai_row_july": {"en": "July sales", "hi": "जुलाई की बिक्री", "mr": "जुलैची विक्री"},
    "ai_row_other_avg": {"en": "Other months, average", "hi": "बाकी महीनों का औसत", "mr": "इतर महिन्यांची सरासरी"},
    "ai_row_august": {"en": "August sales", "hi": "अगस्त की बिक्री", "mr": "ऑगस्टची विक्री"},
    "ai_row_june_bills": {"en": "Sales bills in June", "hi": "जून में बिक्री के बिल", "mr": "जूनमधील विक्रीची बिले"},
    "ai_row_july_bills": {"en": "Sales bills in July", "hi": "जुलाई में बिक्री के बिल", "mr": "जुलैमधील विक्रीची बिले"},
    "ai_row_lowest": {"en": "Lowest bank balance (on {date})", "hi": "बैंक में सबसे कम पैसा ({date} को)",
                      "mr": "बँकेतील सर्वात कमी शिल्लक ({date} रोजी)"},
    "ai_row_items_seen": {"en": "Items the lender sees now", "hi": "लोन देने वाले को अभी दिखने वाली चीज़ें",
                          "mr": "कर्ज देणाऱ्याला आता दिसणाऱ्या गोष्टी"},
    "ai_row_items_total": {"en": "Items in all", "hi": "कुल चीज़ें", "mr": "एकूण गोष्टी"},
    "ai_row_warnings_seen": {"en": "Warnings the lender sees now", "hi": "लोन देने वाले को अभी दिखने वाली चेतावनियाँ",
                             "mr": "कर्ज देणाऱ्याला आता दिसणाऱ्या सूचना"},
    "ai_row_warning_seen": {"en": "Warning the lender sees", "hi": "लोन देने वाले को दिखने वाली चेतावनी",
                            "mr": "कर्ज देणाऱ्याला दिसणारी सूचना"},
    "ai_tpl_who_owes": {"en": "Customers owe you {total}. Call {first} first: {first_old} of it has been unpaid for more than {days} days.",
                        "hi": "ग्राहकों से आपको {total} लेने हैं। पहले {first} को फ़ोन करें: उसमें से {first_old} {days} दिन से ज़्यादा से बाकी है।",
                        "mr": "ग्राहकांकडून तुम्हाला {total} येणे आहे. आधी {first} ला फोन करा: त्यातील {first_old} {days} दिवसांपेक्षा जास्त काळ बाकी आहे."},
    "ai_tpl_loan": {"en": "For a loan of {amount} over {years} years at {rate}% a year, the monthly payment would be {emi}. After both loans, about {left} a month is left on average, before tax and drawings. But the bank was below zero on {days} days, so some months are tight. For another amount, use the sliders under \"Can I afford the loan?\".",
                    "hi": "{amount} के लोन पर, {years} साल के लिए, {rate}% सालाना ब्याज पर, मासिक किस्त {emi} होगी। दोनों लोन के बाद औसतन हर महीने लगभग {left} बचेगा, टैक्स और निजी खर्च से पहले। पर बैंक {days} दिन शून्य से नीचे रहा, इसलिए कुछ महीने तंग रहते हैं। दूसरी रकम के लिए \"क्या मैं यह लोन चुका पाऊँगा?\" के नीचे स्लाइडर इस्तेमाल करें।",
                    "mr": "{amount} कर्जासाठी, {years} वर्षांसाठी, {rate}% वार्षिक व्याजाने, मासिक हप्ता {emi} असेल. दोन्ही कर्जांनंतर सरासरी दर महिन्याला सुमारे {left} उरतील, कर आणि खासगी खर्चाआधी. पण बँक {days} दिवस शून्याखाली होती, म्हणून काही महिने तंग असतात. दुसऱ्या रकमेसाठी \"मला हे कर्ज परवडेल का?\" खालील स्लायडर वापरा."},
    "ai_tpl_sales_drop": {"en": "Sales were {june} in June and {july} in July, against {average} on average in the other months. Only you know why: write your reason in your own words in the box under \"Why did sales drop in June and July?\".",
                          "hi": "जून में बिक्री {june} और जुलाई में {july} रही, जबकि बाकी महीनों का औसत {average} था। वजह सिर्फ़ आप जानते हैं: \"जून और जुलाई में बिक्री क्यों घटी?\" के नीचे वाले खाने में अपने शब्दों में लिखें।",
                          "mr": "जूनमध्ये विक्री {june} आणि जुलैमध्ये {july} होती, तर इतर महिन्यांची सरासरी {average} होती. कारण फक्त तुम्हाला माहीत आहे: \"जून आणि जुलैमध्ये विक्री का घटली?\" खालील चौकटीत तुमच्या शब्दांत लिहा."},
    "ai_tpl_what_to_share": {"en": "With your switches now, the lender sees {shown} of {total} items, including {warnings} warnings. To judge the loan, the lender still needs: {needs}. Strengths in your books: the business covers its loan payments {dscr} times from profit and {cash_dscr} times from cash, and you have {bank} in the bank. Worries a lender will see: {overdue} unpaid for more than {days} days, the bank below zero on {below} days, and the top 3 customers are {top3} of sales. Turn on a switch only if you are happy to share it.",
                             "hi": "अभी के स्विच से लोन देने वाले को {total} में से {shown} चीज़ें दिखती हैं, जिनमें {warnings} चेतावनियाँ हैं। लोन तय करने के लिए उन्हें अभी यह चाहिए: {needs}। आपके खातों की ताकत: कारोबार लोन की किस्तें मुनाफ़े से {dscr} गुना और नकदी से {cash_dscr} गुना चुका सकता है, और बैंक में {bank} है। लोन देने वाले को दिखने वाली चिंताएँ: {overdue} {days} दिन से ज़्यादा से बाकी, बैंक {below} दिन शून्य से नीचे, और 3 बड़े ग्राहक बिक्री का {top3} हैं। स्विच तभी चालू करें जब आप दिखाने को तैयार हों।",
                             "mr": "आताच्या स्विचनुसार कर्ज देणाऱ्याला {total} पैकी {shown} गोष्टी दिसतात, त्यात {warnings} सूचना आहेत. कर्ज ठरवण्यासाठी त्यांना अजून हे हवे: {needs}. तुमच्या हिशोबातील ताकद: व्यवसाय कर्जाचे हप्ते नफ्यातून {dscr} पट आणि रोख रकमेतून {cash_dscr} पट फेडू शकतो, आणि बँकेत {bank} आहेत. कर्ज देणाऱ्याला दिसणाऱ्या चिंता: {overdue} {days} दिवसांपेक्षा जास्त बाकी, बँक {below} दिवस शून्याखाली, आणि 3 मोठे ग्राहक विक्रीच्या {top3} आहेत. दाखवायला तयार असाल तरच स्विच चालू करा."},
    "ai_needs_nothing": {"en": "nothing more (customer names are optional)",
                         "hi": "और कुछ नहीं (ग्राहकों के नाम दिखाना आपकी मर्ज़ी)",
                         "mr": "आणखी काही नाही (ग्राहकांची नावे दाखवणे तुमच्या इच्छेवर)"},
    "ai_row_dscr": {"en": "Loan payments covered, from profit (times)", "hi": "मुनाफ़े से किस्तें कितनी गुना चुकतीं",
                    "mr": "नफ्यातून हप्ते किती पट फेडता येतात"},
    "ai_row_cash_dscr": {"en": "Loan payments covered, from cash (times)", "hi": "नकदी से किस्तें कितनी गुना चुकतीं",
                         "mr": "रोख रकमेतून हप्ते किती पट फेडता येतात"},
    "ai_row_top3": {"en": "Top 3 customers, share of sales", "hi": "3 बड़े ग्राहक, बिक्री में हिस्सा",
                    "mr": "3 मोठे ग्राहक, विक्रीतील वाटा"},
    "ai_tpl_bank": {"en": "You have {bank} in the bank. The lowest was {lowest} on {date}.",
                    "hi": "आपके बैंक में {bank} है। सबसे कम {date} को {lowest} था।",
                    "mr": "तुमच्या बँकेत {bank} आहेत. सर्वात कमी {date} रोजी {lowest} होते."},

    # One label per lender item (used by the owner's preview and the lender screen)
    "item_loan_request": {"en": "Loan asked for", "hi": "माँगा गया लोन", "mr": "मागितलेले कर्ज"},
    "item_new_emi": {"en": "Monthly payment of the new loan", "hi": "नए लोन की मासिक किस्त",
                     "mr": "नवीन कर्जाचा मासिक हप्ता"},
    "item_dscr": {"en": "Repayment capacity from profit", "hi": "मुनाफ़े से लोन चुकाने की क्षमता",
                  "mr": "नफ्यातून कर्ज फेडण्याची क्षमता"},
    "item_cash_dscr": {"en": "Repayment capacity from cash", "hi": "नकद से लोन चुकाने की क्षमता",
                       "mr": "रोख रकमेतून कर्ज फेडण्याची क्षमता"},
    "item_profit_to_cash": {"en": "How profit turns into cash", "hi": "मुनाफ़ा नकद में कैसे बदलता है",
                            "mr": "नफा रोख रकमेत कसा बदलतो"},
    "item_operating_profit": {"en": "Operating profit", "hi": "परिचालन मुनाफ़ा", "mr": "कामकाजी नफा"},
    "item_sales": {"en": "Sales every month", "hi": "हर महीने की बिक्री", "mr": "दर महिन्याची विक्री"},
    "item_sales_drop": {"en": "Facts about June and July", "hi": "जून और जुलाई के तथ्य",
                        "mr": "जून आणि जुलैची तथ्ये"},
    "item_owner_reason": {"en": "Owner's reason for June and July", "hi": "जून और जुलाई की मालिक की वजह",
                          "mr": "जून आणि जुलैचे मालकाचे कारण"},
    "item_existing_loan": {"en": "Existing loan", "hi": "मौजूदा लोन", "mr": "सध्याचे कर्ज"},
    "item_suppliers_owed": {"en": "Owed to suppliers", "hi": "सप्लायरों को देना बाकी",
                            "mr": "पुरवठादारांना देणे बाकी"},
    "item_gst_owed": {"en": "GST not yet paid", "hi": "अभी तक न भरा GST", "mr": "अजून न भरलेला GST"},
    "item_top3_customers": {"en": "3 biggest customers", "hi": "3 सबसे बड़े ग्राहक", "mr": "3 सर्वात मोठे ग्राहक"},
    "item_top3_payment": {"en": "How fast the 3 biggest customers pay",
                          "hi": "3 सबसे बड़े ग्राहक कितनी जल्दी भुगतान करते हैं",
                          "mr": "3 सर्वात मोठे ग्राहक किती लवकर पैसे देतात"},
    "item_customers_owe": {"en": "Customers owe", "hi": "ग्राहकों से लेना बाकी", "mr": "ग्राहकांकडून येणे बाकी"},
    "item_overdue": {"en": "Customer bills unpaid for more than {days} days",
                     "hi": "{days} दिन से ज़्यादा बकाया ग्राहक बिल",
                     "mr": "{days} दिवसांपेक्षा जास्त थकलेली ग्राहक बिले"},
    "item_unpaid_by_customer": {"en": "Unpaid bills, customer by customer", "hi": "ग्राहकवार बकाया बिल",
                                "mr": "ग्राहकनिहाय थकीत बिले"},
    "item_bank": {"en": "Money in the bank", "hi": "बैंक में पैसा", "mr": "बँकेतील पैसे"},
    "item_bank_low": {"en": "Days the bank balance was below zero",
                      "hi": "जिन दिनों बैंक बैलेंस शून्य से नीचे था",
                      "mr": "ज्या दिवशी बँक शिल्लक शून्याखाली होती"},
    "item_balance_after_dues": {"en": "Bank balance after supplier and GST dues",
                                "hi": "सप्लायर और GST देने के बाद बैंक बैलेंस",
                                "mr": "पुरवठादार आणि GST देणी दिल्यानंतरची बँक शिल्लक"},
    "item_warn_sunrise": {"en": "Check: customers not paying but still sent goods",
                          "hi": "जाँच: ग्राहक जो भुगतान नहीं कर रहे पर माल ले रहे हैं",
                          "mr": "तपासणी: पैसे न देणारे पण माल घेणारे ग्राहक"},
    "item_warn_capital": {"en": "Check: name on the capital account", "hi": "जाँच: पूँजी खाते पर नाम",
                          "mr": "तपासणी: भांडवल खात्यावरील नाव"},
    "item_warn_missing_ledgers": {"en": "Check: income tax, drawings and depreciation in the books",
                                  "hi": "जाँच: खातों में इनकम टैक्स, निकासी और घिसावट",
                                  "mr": "तपासणी: हिशोबात आयकर, उचल आणि घसारा"},
    "item_warn_opening": {"en": "Check: do opening balances add up?", "hi": "जाँच: शुरुआती बैलेंस का मिलान",
                          "mr": "तपासणी: सुरुवातीच्या शिलकीचा ताळमेळ"},
    "item_warn_bank_below_zero": {"en": "Check: bank balance below zero", "hi": "जाँच: बैंक बैलेंस शून्य से नीचे",
                                  "mr": "तपासणी: बँक शिल्लक शून्याखाली"},
    "item_warn_pc_granules": {"en": "Check: raw material for PC parts", "hi": "जाँच: PC पुर्ज़ों का कच्चा माल",
                              "mr": "तपासणी: PC भागांचा कच्चा माल"},
    "item_warn_why_borrow": {"en": "Check: money in the bank compared with the loan",
                             "hi": "जाँच: बैंक में पैसा और लोन की तुलना",
                             "mr": "तपासणी: बँकेतील पैसे आणि कर्जाची तुलना"},

    # Assumptions (shown at the bottom)
    "assume_heading": {"en": "Our assumptions", "hi": "हमारे अनुमान", "mr": "आमचे अंदाज"},
    "assume_period": {"en": "Period: {start} to {end}. Bills are aged on {end}.",
                      "hi": "अवधि: {start} से {end} तक। बिल कितने पुराने हैं, यह {end} को गिना गया।",
                      "mr": "कालावधी: {start} ते {end}. बिले किती जुनी आहेत हे {end} रोजी मोजले."},
    "assume_overdue": {"en": "We point out bills unpaid for more than {days} days. Your books have no due dates, so we cannot say when a bill was due.",
                       "hi": "हम {days} दिन से ज़्यादा बकाया बिल अलग दिखाते हैं। आपके खातों में भुगतान की तारीख नहीं है, इसलिए हम नहीं कह सकते कि बिल कब देय था।",
                       "mr": "आम्ही {days} दिवसांपेक्षा जास्त थकलेली बिले वेगळी दाखवतो. तुमच्या हिशोबात देय तारखा नाहीत, त्यामुळे बिल कधी देय होते हे सांगता येत नाही."},
    "assume_new_loan": {"en": "New loan: {amount} at {rate}% a year for {months} months.",
                        "hi": "नया लोन: {amount}, {rate}% सालाना, {months} महीनों के लिए।",
                        "mr": "नवीन कर्ज: {amount}, वर्षाला {rate}%, {months} महिन्यांसाठी."},
    "assume_old_loan": {"en": "Old loan: {principal} a month plus interest at {rate}% a year.",
                        "hi": "पुराना लोन: हर महीने {principal} और {rate}% सालाना ब्याज।",
                        "mr": "जुने कर्ज: दर महिन्याला {principal} आणि वर्षाला {rate}% व्याज."},
    "assume_cash": {"en": "Monthly earnings = (change in bank balance + loan payments made) ÷ 12, before income tax and your own drawings.",
                    "hi": "मासिक कमाई = (बैंक बैलेंस में बदलाव + भरी गई लोन किस्तें) ÷ 12, इनकम टैक्स और आपकी अपनी निकासी से पहले।",
                    "mr": "मासिक कमाई = (बँक शिलकीतील बदल + भरलेले कर्ज हप्ते) ÷ 12, आयकर आणि तुमच्या स्वतःच्या उचलीच्या आधी."},
    "assume_sales": {"en": "Sales are counted without GST.", "hi": "बिक्री GST के बिना गिनी गई है।",
                     "mr": "विक्री GST शिवाय मोजली आहे."},
}

# %% Month names for dates

MONTHS = {
    "en": ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"],
    "hi": ["जनवरी", "फ़रवरी", "मार्च", "अप्रैल", "मई", "जून", "जुलाई", "अगस्त", "सितंबर", "अक्टूबर",
           "नवंबर", "दिसंबर"],
    "mr": ["जानेवारी", "फेब्रुवारी", "मार्च", "एप्रिल", "मे", "जून", "जुलै", "ऑगस्ट", "सप्टेंबर",
           "ऑक्टोबर", "नोव्हेंबर", "डिसेंबर"],
}

LAKH_WORD = {"en": "lakh", "hi": "लाख", "mr": "लाख"}

# %% Helpers


def say(key, language):
    """The sentence for a key in the chosen language. Falls back to English if a language is missing."""
    sentences = TEXT[key]
    if language in sentences:
        return sentences[language]
    return sentences["en"]


def in_lakh(amount):
    """6690694.35 -> 66.91 (a number, for charts). 1 lakh = 1,00,000 rupees."""
    return round(amount / 100000, 2)


def lakh(amount, language):
    """6690694.35 -> '₹66.91 lakh' (or 'लाख'). Two decimals so small changes still show."""
    amount_in_lakh = amount / 100000  # own name, so it does not hide the in_lakh function above
    sign = ""
    if amount_in_lakh < 0:  # the minus goes before the ₹ ('-₹14.03 lakh'), the same as rupees()
        sign = "-"
        amount_in_lakh = -amount_in_lakh
    return sign + "₹" + "{:.2f}".format(amount_in_lakh) + " " + LAKH_WORD[language]  # {:.2f} = 2 digits after the point


def rupees(amount):
    """65578062.5 -> '₹6,55,78,062.50' (full rupees for the lender screen).
    Indian grouping: the last 3 digits, then groups of 2 (thousand, lakh, crore)."""
    sign = ""
    if amount < 0:
        sign = "-"
    text = "{:.2f}".format(abs(amount))  # '65578062.50'
    whole, paise = text.split(".")  # '65578062' and '50'
    groups = [whole[-3:]]  # last 3 digits: '062'
    rest = whole[:-3]  # everything before them: '65578'
    while len(rest) > 0:
        groups.insert(0, rest[-2:])  # take 2 digits from the right and put them in front
        rest = rest[:-2]
    return sign + "₹" + ",".join(groups) + "." + paise


def date_text(iso_date, language):
    """'2026-09-01' -> '1 Sep 2026' (month name in the chosen language)."""
    year = iso_date[0:4]
    month_number = int(iso_date[5:7])
    day = int(iso_date[8:10])  # int() drops the leading zero: '01' -> 1
    month_name = MONTHS[language][month_number - 1]  # list starts at 0, months start at 1
    return str(day) + " " + month_name + " " + year


def month_text(month, language):
    """'2026-06' -> 'Jun 2026' (month name in the chosen language)."""
    month_number = int(month[5:7])
    return MONTHS[language][month_number - 1] + " " + month[0:4]


def placeholders(sentence):
    """The {names} inside a sentence, in order. Used by the tests to check all languages match."""
    names = []
    inside = False
    current = ""
    for letter in sentence:
        if letter == "{":
            inside = True
            current = ""
        elif letter == "}":
            inside = False
            names.append(current)
        elif inside:
            current = current + letter
    return sorted(names)
