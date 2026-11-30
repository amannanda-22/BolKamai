/* BolKamai front end: voice in, editable confirmation, dashboard. No build step, no external libraries. */
(() => {
  'use strict';
  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => Array.from(r.querySelectorAll(s));
  const store = {
    get(k) { try { return localStorage.getItem(k); } catch (e) { return null; } },
    set(k, v) { try { localStorage.setItem(k, v); } catch (e) { /* storage can be blocked */ } },
  };
  const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const svg = (d) => `<span class="ic" aria-hidden="true"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">${d}</svg></span>`;
  const IC = { edit: svg('<path d="M12 20h9"/><path d="M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4Z"/>'), x: svg('<path d="M18 6 6 18"/><path d="m6 6 12 12"/>') };
  const inr = (n) => '₹' + Math.round(n || 0).toLocaleString('en-IN');

  // ---------------------------------------------------------------- i18n (English, Hindi, Telugu)
  const I18N = {
    en: {
      ai_browser: 'Browser voice · tap for AI voice', sim_chip: 'Demo: unclear mic (“petrol forty”)',
      hero_h: 'Just say it.', hero_s: 'Orders, petrol, waiting time. In English, हिन्दी or a mix. తెలుగు (beta).', fab: 'Speak',
      ai_on: 'AI voice on · speak in any language', ai_off: 'Offline mode · simple phrases',
      heard_h: 'Not sure what this was', heard_said: 'I heard:', heard_none: 'I could not hear anything. Hold the phone closer and try again.',
      heard_pick: 'Is {n} an earning or an expense?', heard_help: 'Try: “Order 180, petrol 40” or type below.',
      ai_fail: 'AI could not process that: {m}', ai_back: 'AI voice is not responding. Switched to browser voice.',
      ai_test: 'Test AI', ai_testing: 'Testing…', tap_done: 'Speak now. It stops by itself, or tap to finish.', crafting: 'Understanding…',
      tagline: 'Speak. Confirm. Know your real earnings.', language: 'Language',
      safety: 'Use BolKamai only when you are safely stopped. Never while riding.',
      sample_note: 'You are looking at SAMPLE data, not real rider records.', clear_sample: 'Clear sample data',
      tap_to_speak: 'Tap and speak', listening: 'Listening…', thinking: 'Understanding…',
      type_ph: 'Or type here: Order 180, petrol 40', go: 'Go', try_saying: 'Try saying',
      detected: 'Detected entry', confirm: 'Confirm', edit: 'Edit', done_editing: 'Done editing', discard: 'Discard',
      speak_again: 'Speak again', pick_amount: 'Pick the right amount first', replay: 'Play again',
      shift: 'Shift', start_shift: 'Start shift', end_shift: 'End shift', dashboard: 'Dashboard', today: 'Today',
      week: '7 days', includes_sample: 'Includes sample data', net: 'Net earnings', gross: 'Gross', expenses: 'Expenses',
      per_hour: 'Per hour', orders: 'Orders', waiting: 'Waiting', target: 'Daily target', set: 'Set', charts: 'Charts',
      last7: 'Last 7 days (net)', exp_breakdown: 'Expense breakdown', platforms: 'Platform-wise earnings',
      records: 'Records', add_manual: '+ Add entry manually', reminders: 'Reminders', rem_type: 'Type',
      rem_date: 'Due / expiry date', rem_time: 'Remind me at', rem_lead: 'Start reminding', rem_add: 'Add reminder',
      rem_hint: 'Reminders show here and as phone notifications while BolKamai is open in your browser.',
      notif: 'Allow notifications', payout: 'Weekly payout check', pay_amt: 'Payout you received (₹)',
      platform: 'Platform', compare: 'Compare with my records',
      pay_hint: 'BolKamai cannot see your platform account. It only compares with what you recorded in the last 7 days.',
      statement: 'Income statement',
      st_hint: 'A self-recorded summary for your own records or to support a loan application. It is not an official income certificate.',
      st_view: 'View', st_dl: 'Download', csv: 'CSV', load_sample: 'Load sample data', reset: 'Delete all my data',
      edit_record: 'Edit record', amount: 'Amount (₹)', minutes: 'Minutes', category: 'Category', save: 'Save',
      cancel: 'Cancel', type: 'Type', time: 'Time',
      ty_earning: 'Delivery earning', ty_incentive: 'Incentive', ty_tip: 'Tip', ty_expense: 'Expense', ty_fine: 'Fine',
      ty_wait: 'Waiting time', ty_start_shift: 'Shift start', ty_end_shift: 'Shift end', ty_set_target: 'Daily target',
      ty_payout_check: 'Platform payout (to compare)',
      cat_fuel: 'Fuel', cat_food: 'Food / tea', cat_repair: 'Servicing / repair', cat_parking: 'Parking / toll',
      cat_phone: 'Recharge', cat_fine: 'Fine', cat_other: 'Other',
      g_fuel: 'Fuel', g_servicing: 'Servicing', g_fines: 'Fines', g_other: 'Other',
      rk_service: 'Bike service', rk_insurance: 'Insurance expiry', rk_licence: 'Driving licence expiry', rk_other: 'Other',
      p_today: 'Today', p_week: 'Last 7 days', no_data: 'No data yet', no_shift: 'No shift running',
      shift_running: 'Shift running since', worked: 'worked', no_hours: 'Start and end a shift to see hourly earning',
      no_target: 'No target set', in_days: 'in {n} days', overdue: 'expired {n} days ago', today_due: 'due today',
      saved_n: '{n} saved', not_understood: 'I could not understand that. Please speak again or type.',
      no_speech: 'Voice recognition is not available in this browser. Please use Chrome, or type.',
      no_speech_heard: 'I did not hear anything. Please speak again.',
      mic_blocked: 'Microphone permission was blocked. Allow it in your browser settings.',
      no_mic: 'No microphone found.', no_voice: 'This device has no voice for this language, so the answer is shown as text only.', vn_te_yes: 'Telugu is in beta. Your device has a Telugu voice, so replies will also be spoken.', vn_te_no: 'Telugu is in beta. This device has no Telugu voice, so replies are shown as text only.', vn_other_no: 'This device has no voice for this language. Replies are shown as text only.', net_err: 'Voice recognition needs internet. You can also type.',
      speech_err: 'Voice recognition had a problem. Please try again.', all_platforms: 'All platforms',
      confirm_delete: 'Delete this record?', confirm_reset: 'Delete ALL data permanently?', sample_tag: 'SAMPLE',
      working_total: 'Working time in this view', due_banner: '{what}: {when}',
      pay_match: 'Your payout matches what you recorded ({rec} in the last 7 days).',
      pay_more: 'Payout is {diff} more than you recorded ({rec}). You may have missed logging some orders or incentives.',
      pay_less: "Payout is {diff} less than you recorded ({rec}). Check cancelled orders, deductions or pending incentives in the platform's own statement.",
      you_said: 'You said', min: 'min', answer: 'Answer',
    },
    hi: {
      ai_browser: 'ब्राउज़र वॉइस · AI वॉइस के लिए टैप करें', sim_chip: 'डेमो: अस्पष्ट आवाज़ (“पेट्रोल चालीस”)',
      hero_h: 'बस बोलिए।', hero_s: 'ऑर्डर, पेट्रोल, इंतज़ार। हिन्दी, English या मिक्स। తెలుగు (beta)।', fab: 'बोलें',
      ai_on: 'AI वॉइस चालू · किसी भी भाषा में बोलें', ai_off: 'ऑफलाइन मोड · सरल वाक्य',
      heard_h: 'समझ नहीं आया', heard_said: 'मैंने सुना:', heard_none: 'कुछ सुनाई नहीं दिया। फोन पास रखकर दोबारा बोलें।',
      heard_pick: '{n} कमाई है या खर्च?', heard_help: 'कहें: “ऑर्डर 180, पेट्रोल 40” या नीचे टाइप करें।',
      ai_fail: 'AI समझ नहीं पाया: {m}', ai_back: 'AI वॉइस जवाब नहीं दे रहा। ब्राउज़र वॉइस पर चले गए।',
      ai_test: 'AI टेस्ट करें', ai_testing: 'जाँच हो रही है…', tap_done: 'अब बोलें। अपने-आप रुकेगा, या टैप करके पूरा करें।', crafting: 'समझ रहे हैं…',
      tagline: 'बोलिए। पक्का कीजिए। असली कमाई जानिए।', language: 'भाषा',
      safety: 'BolKamai तभी इस्तेमाल करें जब आप सुरक्षित रूप से रुके हों। गाड़ी चलाते समय कभी नहीं।',
      sample_note: 'आप सैंपल डेटा देख रहे हैं, यह असली राइडर रिकॉर्ड नहीं है।', clear_sample: 'सैंपल डेटा हटाएं',
      tap_to_speak: 'दबाएं और बोलें', listening: 'सुन रहा हूँ…', thinking: 'समझ रहा हूँ…',
      type_ph: 'या यहाँ टाइप करें: ऑर्डर 180, पेट्रोल 40', go: 'ठीक है', try_saying: 'ऐसे बोलें',
      detected: 'पहचानी गई एंट्री', confirm: 'पक्का करें', edit: 'बदलें', done_editing: 'बदलाव पूरा', discard: 'रद्द करें',
      speak_again: 'दोबारा बोलें', pick_amount: 'पहले सही रकम चुनें', replay: 'दोबारा सुनें',
      shift: 'शिफ्ट', start_shift: 'शिफ्ट शुरू', end_shift: 'शिफ्ट खत्म', dashboard: 'डैशबोर्ड', today: 'आज',
      week: '7 दिन', includes_sample: 'सैंपल डेटा शामिल है', net: 'नेट कमाई', gross: 'कुल कमाई', expenses: 'खर्च',
      per_hour: 'प्रति घंटा', orders: 'ऑर्डर', waiting: 'इंतज़ार', target: 'रोज़ का टारगेट', set: 'सेट करें', charts: 'चार्ट',
      last7: 'पिछले 7 दिन (नेट)', exp_breakdown: 'खर्च का बंटवारा', platforms: 'प्लेटफ़ॉर्म के हिसाब से कमाई',
      records: 'रिकॉर्ड', add_manual: '+ हाथ से एंट्री जोड़ें', reminders: 'रिमाइंडर', rem_type: 'प्रकार',
      rem_date: 'आख़िरी तारीख़', rem_time: 'इस समय याद दिलाएं', rem_lead: 'कब से याद दिलाएं', rem_add: 'रिमाइंडर जोड़ें',
      rem_hint: 'रिमाइंडर यहाँ और फ़ोन नोटिफ़िकेशन में दिखेंगे, जब तक BolKamai ब्राउज़र में खुला है।',
      notif: 'नोटिफ़िकेशन की अनुमति दें', payout: 'साप्ताहिक पेआउट जाँच', pay_amt: 'मिला हुआ पेआउट (₹)',
      platform: 'प्लेटफ़ॉर्म', compare: 'मेरे रिकॉर्ड से मिलाएं',
      pay_hint: 'BolKamai आपका प्लेटफ़ॉर्म अकाउंट नहीं देख सकता। यह सिर्फ़ पिछले 7 दिन के आपके दर्ज किए रिकॉर्ड से मिलान करता है।',
      statement: 'इनकम स्टेटमेंट',
      st_hint: 'यह आपके अपने रिकॉर्ड का सारांश है, जो लोन आवेदन में सहायक हो सकता है। यह आधिकारिक आय प्रमाणपत्र नहीं है।',
      st_view: 'देखें', st_dl: 'डाउनलोड', csv: 'CSV', load_sample: 'सैंपल डेटा लोड करें', reset: 'मेरा सारा डेटा हटाएं',
      edit_record: 'रिकॉर्ड बदलें', amount: 'रकम (₹)', minutes: 'मिनट', category: 'श्रेणी', save: 'सेव करें',
      cancel: 'रद्द करें', type: 'प्रकार', time: 'समय',
      ty_earning: 'डिलीवरी कमाई', ty_incentive: 'इंसेंटिव', ty_tip: 'टिप', ty_expense: 'खर्च', ty_fine: 'चालान / जुर्माना',
      ty_wait: 'इंतज़ार का समय', ty_start_shift: 'शिफ्ट शुरू', ty_end_shift: 'शिफ्ट खत्म', ty_set_target: 'रोज़ का टारगेट',
      ty_payout_check: 'प्लेटफ़ॉर्म पेआउट (मिलान के लिए)',
      cat_fuel: 'पेट्रोल / ईंधन', cat_food: 'खाना / चाय', cat_repair: 'सर्विसिंग / मरम्मत', cat_parking: 'पार्किंग / टोल',
      cat_phone: 'रिचार्ज', cat_fine: 'चालान', cat_other: 'अन्य',
      g_fuel: 'ईंधन', g_servicing: 'सर्विसिंग', g_fines: 'चालान', g_other: 'अन्य',
      rk_service: 'बाइक सर्विस', rk_insurance: 'बीमा की आख़िरी तारीख़', rk_licence: 'ड्राइविंग लाइसेंस की आख़िरी तारीख़', rk_other: 'अन्य',
      p_today: 'आज', p_week: 'पिछले 7 दिन', no_data: 'अभी डेटा नहीं है', no_shift: 'कोई शिफ्ट नहीं चल रही',
      shift_running: 'शिफ्ट चल रही है, शुरू:', worked: 'काम किया', no_hours: 'घंटे की कमाई के लिए शिफ्ट शुरू और खत्म करें',
      no_target: 'टारगेट सेट नहीं', in_days: '{n} दिन में', overdue: '{n} दिन पहले खत्म', today_due: 'आज आख़िरी दिन',
      saved_n: '{n} एंट्री सेव हुईं', not_understood: 'समझ नहीं आया। दोबारा बोलें या टाइप करें।',
      no_speech: 'इस ब्राउज़र में आवाज़ पहचान नहीं है। कृपया Chrome इस्तेमाल करें या टाइप करें।',
      no_speech_heard: 'कुछ सुनाई नहीं दिया। दोबारा बोलें।', mic_blocked: 'माइक की अनुमति नहीं मिली। ब्राउज़र सेटिंग में अनुमति दें।',
      no_mic: 'माइक नहीं मिला।', no_voice: 'इस डिवाइस में इस भाषा की आवाज़ नहीं है, इसलिए जवाब सिर्फ़ लिखा दिख रहा है।', vn_te_yes: 'तेलुगु बीटा में है। आपके डिवाइस में तेलुगु आवाज़ है, इसलिए जवाब बोलकर भी सुनाया जाएगा।', vn_te_no: 'तेलुगु बीटा में है। इस डिवाइस में तेलुगु आवाज़ नहीं है, इसलिए जवाब सिर्फ़ लिखकर दिखाया जाएगा।', vn_other_no: 'इस डिवाइस में इस भाषा की आवाज़ नहीं है। जवाब सिर्फ़ लिखकर दिखाया जाएगा।', net_err: 'आवाज़ पहचान के लिए इंटरनेट चाहिए। टाइप भी कर सकते हैं।',
      speech_err: 'आवाज़ पहचान में दिक्कत हुई। दोबारा कोशिश करें।', all_platforms: 'सभी प्लेटफ़ॉर्म',
      confirm_delete: 'यह रिकॉर्ड हटाएं?', confirm_reset: 'सारा डेटा हमेशा के लिए हटाएं?', sample_tag: 'सैंपल',
      working_total: 'इस व्यू में काम का समय', due_banner: '{what}: {when}',
      pay_match: 'पेआउट आपके रिकॉर्ड से मेल खाता है (पिछले 7 दिन में {rec} दर्ज)।',
      pay_more: 'पेआउट आपके रिकॉर्ड से {diff} ज़्यादा है ({rec} दर्ज)। हो सकता है कुछ ऑर्डर या इंसेंटिव दर्ज करना रह गया हो।',
      pay_less: 'पेआउट आपके रिकॉर्ड से {diff} कम है ({rec} दर्ज)। प्लेटफ़ॉर्म के अपने स्टेटमेंट में कैंसिल ऑर्डर, कटौती या बाकी इंसेंटिव देखें।',
      you_said: 'आपने कहा', min: 'मिनट', answer: 'जवाब',
    },
    te: {
      ai_browser: 'బ్రౌజర్ వాయిస్ · AI వాయిస్ కోసం ట్యాప్ చేయండి', sim_chip: 'డెమో: అస్పష్టమైన మైక్ (“పెట్రోల్ నలభై”)',
      hero_h: 'చెప్పండి చాలు.', hero_s: 'ఆర్డర్లు, పెట్రోల్, ఎదురుచూపు. తెలుగు (beta), हिन्दी, English లేదా మిక్స్.', fab: 'చెప్పండి',
      ai_on: 'AI వాయిస్ ఆన్ · ఏ భాషలోనైనా మాట్లాడండి', ai_off: 'ఆఫ్‌లైన్ మోడ్ · సరళమైన వాక్యాలు',
      heard_h: 'అర్థం కాలేదు', heard_said: 'నేను విన్నది:', heard_none: 'ఏమీ వినిపించలేదు. ఫోన్ దగ్గరగా పెట్టి మళ్లీ చెప్పండి.',
      heard_pick: '{n} సంపాదనా లేక ఖర్చా?', heard_help: 'ఇలా చెప్పండి: “ఆర్డర్ 180, పెట్రోల్ 40” లేదా కింద టైప్ చేయండి.',
      ai_fail: 'AI అర్థం చేసుకోలేకపోయింది: {m}', ai_back: 'AI వాయిస్ స్పందించడం లేదు. బ్రౌజర్ వాయిస్‌కు మారాం.',
      ai_test: 'AI పరీక్షించండి', ai_testing: 'పరీక్షిస్తోంది…', tap_done: 'ఇప్పుడు చెప్పండి. ఆటోమేటిక్‌గా ఆగుతుంది, లేదా ట్యాప్ చేయండి.', crafting: 'అర్థం చేసుకుంటోంది…',
      tagline: 'మాట్లాడండి. నిర్ధారించండి. అసలైన సంపాదన తెలుసుకోండి.', language: 'భాష',
      safety: 'సురక్షితంగా ఆగినప్పుడు మాత్రమే BolKamai వాడండి. బండి నడుపుతున్నప్పుడు ఎప్పుడూ వద్దు.',
      sample_note: 'మీరు శాంపిల్ డేటా చూస్తున్నారు, ఇవి అసలైన రికార్డులు కావు.', clear_sample: 'శాంపిల్ డేటా తొలగించండి',
      tap_to_speak: 'నొక్కి మాట్లాడండి', listening: 'వింటున్నాను…', thinking: 'అర్థం చేసుకుంటున్నాను…',
      type_ph: 'లేదా ఇక్కడ టైప్ చేయండి: ఆర్డర్ 180, పెట్రోల్ 40', go: 'సరే', try_saying: 'ఇలా చెప్పండి',
      detected: 'గుర్తించిన ఎంట్రీ', confirm: 'నిర్ధారించు', edit: 'మార్చు', done_editing: 'మార్పు పూర్తి', discard: 'రద్దు',
      speak_again: 'మళ్లీ చెప్పండి', pick_amount: 'ముందు సరైన మొత్తం ఎంచుకోండి', replay: 'మళ్లీ వినండి',
      shift: 'షిఫ్ట్', start_shift: 'షిఫ్ట్ ప్రారంభం', end_shift: 'షిఫ్ట్ ముగింపు', dashboard: 'డ్యాష్‌బోర్డ్', today: 'ఈరోజు',
      week: '7 రోజులు', includes_sample: 'శాంపిల్ డేటా కలిసి ఉంది', net: 'నికర సంపాదన', gross: 'మొత్తం సంపాదన', expenses: 'ఖర్చులు',
      per_hour: 'గంటకు', orders: 'ఆర్డర్లు', waiting: 'వేచి ఉండటం', target: 'రోజువారీ టార్గెట్', set: 'సెట్', charts: 'చార్టులు',
      last7: 'గత 7 రోజులు (నికరం)', exp_breakdown: 'ఖర్చుల విభజన', platforms: 'ప్లాట్‌ఫామ్ వారీ సంపాదన',
      records: 'రికార్డులు', add_manual: '+ చేతితో ఎంట్రీ జోడించండి', reminders: 'రిమైండర్లు', rem_type: 'రకం',
      rem_date: 'చివరి తేదీ', rem_time: 'ఈ సమయానికి గుర్తు చేయండి', rem_lead: 'ఎప్పటి నుండి గుర్తు చేయాలి', rem_add: 'రిమైండర్ జోడించండి',
      rem_hint: 'BolKamai బ్రౌజర్‌లో తెరిచి ఉన్నంత వరకు రిమైండర్లు ఇక్కడ, ఫోన్ నోటిఫికేషన్లలో కనిపిస్తాయి.',
      notif: 'నోటిఫికేషన్లకు అనుమతించండి', payout: 'వారపు పేఔట్ తనిఖీ', pay_amt: 'అందిన పేఔట్ (₹)',
      platform: 'ప్లాట్‌ఫామ్', compare: 'నా రికార్డులతో పోల్చండి',
      pay_hint: 'BolKamai మీ ప్లాట్‌ఫామ్ ఖాతాను చూడలేదు. గత 7 రోజుల్లో మీరు నమోదు చేసిన రికార్డులతో మాత్రమే పోలుస్తుంది.',
      statement: 'ఆదాయ స్టేట్‌మెంట్',
      st_hint: 'ఇది మీ స్వంత రికార్డుల సారాంశం, రుణ దరఖాస్తుకు సహాయకంగా ఉపయోగపడవచ్చు. ఇది అధికారిక ఆదాయ ధృవపత్రం కాదు.',
      st_view: 'చూడండి', st_dl: 'డౌన్‌లోడ్', csv: 'CSV', load_sample: 'శాంపిల్ డేటా లోడ్ చేయండి', reset: 'నా డేటా అంతా తొలగించండి',
      edit_record: 'రికార్డు మార్చండి', amount: 'మొత్తం (₹)', minutes: 'నిమిషాలు', category: 'వర్గం', save: 'సేవ్',
      cancel: 'రద్దు', type: 'రకం', time: 'సమయం',
      ty_earning: 'డెలివరీ సంపాదన', ty_incentive: 'ఇన్సెంటివ్', ty_tip: 'టిప్', ty_expense: 'ఖర్చు', ty_fine: 'జరిమానా',
      ty_wait: 'వేచి ఉన్న సమయం', ty_start_shift: 'షిఫ్ట్ ప్రారంభం', ty_end_shift: 'షిఫ్ట్ ముగింపు', ty_set_target: 'రోజువారీ టార్గెట్',
      ty_payout_check: 'ప్లాట్‌ఫామ్ పేఔట్ (పోల్చడానికి)',
      cat_fuel: 'పెట్రోల్ / ఇంధనం', cat_food: 'భోజనం / టీ', cat_repair: 'సర్వీసింగ్ / రిపేర్', cat_parking: 'పార్కింగ్ / టోల్',
      cat_phone: 'రీఛార్జ్', cat_fine: 'జరిమానా', cat_other: 'ఇతర',
      g_fuel: 'ఇంధనం', g_servicing: 'సర్వీసింగ్', g_fines: 'జరిమానాలు', g_other: 'ఇతర',
      rk_service: 'బైక్ సర్వీస్', rk_insurance: 'బీమా గడువు', rk_licence: 'డ్రైవింగ్ లైసెన్స్ గడువు', rk_other: 'ఇతర',
      p_today: 'ఈరోజు', p_week: 'గత 7 రోజులు', no_data: 'ఇంకా డేటా లేదు', no_shift: 'ఏ షిఫ్ట్ నడవడం లేదు',
      shift_running: 'షిఫ్ట్ నడుస్తోంది, ప్రారంభం:', worked: 'పని చేశారు', no_hours: 'గంట సంపాదన చూడటానికి షిఫ్ట్ ప్రారంభం, ముగింపు నమోదు చేయండి',
      no_target: 'టార్గెట్ సెట్ చేయలేదు', in_days: '{n} రోజుల్లో', overdue: '{n} రోజుల క్రితం ముగిసింది', today_due: 'ఈరోజే చివరి రోజు',
      saved_n: '{n} ఎంట్రీలు సేవ్ అయ్యాయి', not_understood: 'అర్థం కాలేదు. మళ్లీ చెప్పండి లేదా టైప్ చేయండి.',
      no_speech: 'ఈ బ్రౌజర్‌లో వాయిస్ గుర్తింపు లేదు. Chrome వాడండి లేదా టైప్ చేయండి.',
      no_speech_heard: 'ఏమీ వినిపించలేదు. మళ్లీ చెప్పండి.', mic_blocked: 'మైక్ అనుమతి లేదు. బ్రౌజర్ సెట్టింగ్స్‌లో అనుమతించండి.',
      no_mic: 'మైక్ దొరకలేదు.', no_voice: 'ఈ పరికరంలో ఈ భాషకు వాయిస్ లేదు, అందుకే జవాబు టెక్స్ట్‌గా మాత్రమే చూపిస్తున్నాం.', vn_te_yes: 'తెలుగు బీటాలో ఉంది. మీ పరికరంలో తెలుగు వాయిస్ ఉంది, కాబట్టి జవాబు మాటల్లో కూడా వినిపిస్తుంది.', vn_te_no: 'తెలుగు బీటాలో ఉంది. ఈ పరికరంలో తెలుగు వాయిస్ లేదు, కాబట్టి జవాబు టెక్స్ట్‌గా మాత్రమే చూపిస్తాం.', vn_other_no: 'ఈ పరికరంలో ఈ భాషకు వాయిస్ లేదు. జవాబు టెక్స్ట్‌గా మాత్రమే చూపిస్తాం.', net_err: 'వాయిస్ గుర్తింపుకు ఇంటర్నెట్ కావాలి. టైప్ కూడా చేయవచ్చు.',
      speech_err: 'వాయిస్ గుర్తింపులో సమస్య. మళ్లీ ప్రయత్నించండి.', all_platforms: 'అన్ని ప్లాట్‌ఫామ్‌లు',
      confirm_delete: 'ఈ రికార్డు తొలగించాలా?', confirm_reset: 'డేటా అంతా శాశ్వతంగా తొలగించాలా?', sample_tag: 'శాంపిల్',
      working_total: 'ఈ వ్యూలో పని సమయం', due_banner: '{what}: {when}',
      pay_match: 'పేఔట్ మీ రికార్డులతో సరిపోతోంది (గత 7 రోజుల్లో {rec} నమోదు).',
      pay_more: 'పేఔట్ మీ రికార్డుల కంటే {diff} ఎక్కువ ({rec} నమోదు). కొన్ని ఆర్డర్లు లేదా ఇన్సెంటివ్లు నమోదు చేయడం మర్చిపోయి ఉండవచ్చు.',
      pay_less: 'పేఔట్ మీ రికార్డుల కంటే {diff} తక్కువ ({rec} నమోదు). ప్లాట్‌ఫామ్ స్వంత స్టేట్‌మెంట్‌లో రద్దైన ఆర్డర్లు, కోతలు లేదా పెండింగ్ ఇన్సెంటివ్లు చూడండి.',
      you_said: 'మీరు చెప్పింది', min: 'ని.', answer: 'సమాధానం',
    },
  };
  const SPEECH_LANG = { en: 'en-IN', hi: 'hi-IN', te: 'te-IN' };
  const EXAMPLES = {
    en: ['Order 180, petrol 40, 25 minute wait', 'Aaj 500 rupaye kamaya', 'Bike servicing ki 600 rupaye kharch hua',
      'Shift start at 9 AM', 'Aaj kitna kamaya?', 'Which platform gave me better earnings this week?'],
    hi: ['ऑर्डर 180, पेट्रोल 40', 'आज 500 रुपये कमाया', 'बाइक सर्विसिंग 600 रुपये खर्च', 'शिफ्ट शुरू सुबह 9 बजे',
      'आज कितना कमाया?', 'पेट्रोल पर कितना खर्च हुआ?'],
    te: ['ఆర్డర్ 180, పెట్రోల్ 40', 'ఈరోజు 500 సంపాదించా', 'బైక్ సర్వీసింగ్ 600 ఖర్చు', 'షిఫ్ట్ స్టార్ట్ ఉదయం 9 గంటలకు',
      'ఈరోజు ఎంత సంపాదించాను?', 'పెట్రోల్ ఖర్చు ఎంత?'],
  };
  const PLATFORMS = ['Swiggy', 'Zomato', 'Blinkit', 'Zepto', 'Rapido', 'Uber', 'Ola', 'Porter', 'Amazon', 'Flipkart', 'Other'];
  const CATS = ['fuel', 'food', 'repair', 'parking', 'phone', 'other'];
  const MONEY_TYPES = ['earning', 'incentive', 'tip', 'expense', 'fine', 'set_target', 'payout_check'];
  const TYPE_CHOICES = ['earning', 'incentive', 'tip', 'expense', 'fine', 'wait'];

  let lang = ['en', 'hi', 'te'].includes(store.get('bk_lang')) ? store.get('bk_lang') : 'en';
  let cfg = { tz_offset_minutes: 330 };
  let period = 'today';
  let pending = [];
  let editing = false;
  let listening = false;
  let rec = null;
  let reminders = [];
  let lastAnswer = null;
  const t = (k, vars) => {
    let s = (I18N[lang] && I18N[lang][k]) || I18N.en[k] || k;
    if (vars) for (const [a, b] of Object.entries(vars)) s = s.replace('{' + a + '}', b);
    return s;
  };

  // ---------------------------------------------------------------- helpers
  async function api(path, opts = {}) {
    const init = { method: opts.method || 'GET', headers: { 'Content-Type': 'application/json' } };
    if (opts.body !== undefined) init.body = JSON.stringify(opts.body);
    const r = await fetch(path, init);
    if (!r.ok) {
      let msg = 'Something went wrong';
      try { const j = await r.json(); msg = typeof j.detail === 'string' ? j.detail : msg; } catch (e) { /* ignore */ }
      throw new Error(msg);
    }
    return r.json();
  }
  const local = (ts) => new Date((ts + cfg.tz_offset_minutes * 60) * 1000);
  const clock = (ts) => {
    const d = local(ts); let h = d.getUTCHours(); const m = String(d.getUTCMinutes()).padStart(2, '0');
    const ap = h >= 12 ? 'PM' : 'AM'; h = h % 12 || 12; return `${h}:${m} ${ap}`;
  };
  const dayLabel = (ts) => { const d = local(ts); return `${d.getUTCDate()}/${d.getUTCMonth() + 1}`; };
  const hhmm12 = (hhmmStr) => { const [h, m] = hhmmStr.split(':').map(Number); return clock(Date.UTC(2000, 0, 1, h, m) / 1000 - cfg.tz_offset_minutes * 60); };
  const dur = (secs) => { const m = Math.max(0, Math.round(secs / 60)); return `${Math.floor(m / 60)}h ${String(m % 60).padStart(2, '0')}m`; };

  function toast(text, kind = 'ok') {
    const el = document.createElement('div');
    el.className = 'toast ' + (kind === 'ok' ? '' : kind); el.textContent = text;
    $('#toasts').appendChild(el); setTimeout(() => el.remove(), 6000);
  }
  function setStatus(s) { $('#status').textContent = s; }

  function voiceFor(l) {
    const voices = (window.speechSynthesis && speechSynthesis.getVoices()) || [];
    return voices.find((v) => v.lang && v.lang.replace('_', '-').toLowerCase() === SPEECH_LANG[l].toLowerCase())
      || voices.find((v) => v.lang && v.lang.toLowerCase().startsWith(l));
  }
  const noVoiceToldFor = {};
  function speak(text, l) {
    if (!text || !('speechSynthesis' in window)) return;
    try {
      speechSynthesis.cancel();
      const u = new SpeechSynthesisUtterance(text);
      const L = (l && SPEECH_LANG[l]) ? l : lang;
      u.lang = SPEECH_LANG[L]; const v = voiceFor(L);
      if (v) u.voice = v;
      else if (L !== 'en' && speechSynthesis.getVoices().length) {
        // No voice for this language on the device. An English voice reading Telugu or Hindi script is noise,
        // so stay silent, keep the text on screen and say why (once).
        if (!noVoiceToldFor[L]) { noVoiceToldFor[L] = 1; toast(t('no_voice'), 'info'); }
        return;
      }
      speechSynthesis.speak(u);
    } catch (e) { /* speech output is a bonus, never a blocker */ }
  }

  // ---------------------------------------------------------------- i18n apply
  function fillSelect(sel, opts, value) {
    sel.innerHTML = opts.map(([v, l]) => `<option value="${esc(v)}">${esc(l)}</option>`).join('');
    if (value !== undefined) sel.value = value;
  }
  function applyI18n() {
    document.documentElement.lang = lang;
    $$('[data-i18n]').forEach((el) => { el.textContent = t(el.dataset.i18n); });
    $$('[data-i18n-ph]').forEach((el) => { el.placeholder = t(el.dataset.i18nPh); });
    $('#mic').setAttribute('aria-label', t('tap_to_speak'));
    if (!listening) setStatus(t('tap_to_speak'));
    if ($('#aiTest')) $('#aiTest').textContent = t('ai_test');
    $('#examples').innerHTML = EXAMPLES[lang].map((e) => `<button type="button" class="chip">${esc(e)}</button>`).join('')
      + `<button type="button" class="chip sim" data-sim="1" title="Simulates a low-confidence microphone result">${esc(t('sim_chip'))}</button>`;
    fillSelect($('#payPlat'), [['', t('all_platforms')], ...PLATFORMS.filter((p) => p !== 'Other').map((p) => [p, p])]);
    fillSelect($('#remKind'), ['service', 'insurance', 'licence', 'other'].map((k) => [k, t('rk_' + k)]));
    fillSelect($('#eCat'), CATS.map((c) => [c, t('cat_' + c)]));
    fillSelect($('#ePlat'), [['', '–'], ...PLATFORMS.map((p) => [p, p])]);
    renderPending(); renderAnswer(); if (lastSummary) renderSummary(lastSummary); renderReminders(); updateAiPill(); updateVoiceNote();
  }

  // ---------------------------------------------------------------- pending (editable confirmation card)
  let sayText = '';
  function itemSummary(it) {
    let label = t('ty_' + it.type); let value = '';
    if (it.type === 'expense' && it.category) label += ' · ' + t('cat_' + it.category);
    if (it.platform) label += ' · ' + it.platform;
    if (it.type === 'wait') value = (it.minutes ?? '?') + ' ' + t('min');
    else if (it.type === 'start_shift' || it.type === 'end_shift') value = it.at ? hhmm12(it.at) : '';
    else if (MONEY_TYPES.includes(it.type)) value = it.amount != null ? inr(it.amount) : '?';
    return `<div class="line"><span>${esc(label)}</span><b>${esc(value)}</b></div>`;
  }
  function itemFields(it, i) {
    const d = `data-i="${i}"`; let h = '';
    if (TYPE_CHOICES.includes(it.type)) {
      h += `<label>${esc(t('type'))}<select ${d} data-f="type">${TYPE_CHOICES.map((c) => `<option value="${c}" ${c === it.type ? 'selected' : ''}>${esc(t('ty_' + c))}</option>`).join('')}</select></label>`;
    }
    if (MONEY_TYPES.includes(it.type)) {
      h += `<label>${esc(t('amount'))}<input type="number" min="1" inputmode="numeric" ${d} data-f="amount" value="${it.amount ?? ''}"></label>`;
    }
    if (it.type === 'wait') {
      h += `<label>${esc(t('minutes'))}<input type="number" min="1" inputmode="numeric" ${d} data-f="minutes" value="${it.minutes ?? ''}"></label>`;
    }
    if (it.type === 'expense') {
      h += `<label>${esc(t('category'))}<select ${d} data-f="category">${CATS.map((c) => `<option value="${c}" ${c === (it.category || 'other') ? 'selected' : ''}>${esc(t('cat_' + c))}</option>`).join('')}</select></label>`;
    }
    if (['earning', 'incentive', 'tip', 'payout_check'].includes(it.type)) {
      h += `<label>${esc(t('platform'))}<select ${d} data-f="platform"><option value="">–</option>${PLATFORMS.map((p) => `<option ${p === it.platform ? 'selected' : ''}>${esc(p)}</option>`).join('')}</select></label>`;
    }
    if (it.type === 'start_shift' || it.type === 'end_shift') {
      h += `<label>${esc(t('time'))}<input type="time" ${d} data-f="at" value="${esc(it.at || '')}"></label>`;
    }
    return h;
  }
  function renderPending() {
    const box = $('#pending');
    if (!pending.length) { box.hidden = true; box.innerHTML = ''; return; }
    box.hidden = false;
    const unsure = pending.some((p) => p.uncertain);
    const items = pending.map((it, i) => {
      const warn = it.uncertain ? `<div class="unsure"><b>?</b> ${esc(sayClarify || '')}<div class="opts">${(it.options || []).map((o) => `<button type="button" class="btn small ghost" data-opt="${i}" data-val="${o}">${inr(o)}</button>`).join('')}</div></div>` : '';
      return `<div class="item"><div class="line" style="align-items:flex-start"><div style="flex:1">${itemSummary(it)}</div><button class="x" data-del="${i}" aria-label="${esc(t('discard'))}">${IC.x}</button></div>${editing ? itemFields(it, i) : ''}${warn}</div>`;
    }).join('');
    box.innerHTML = `<h2>${esc(t('detected'))}</h2>${sayText ? `<div class="say">${esc(sayText)} <button type="button" class="link" id="replay">${esc(t('replay'))}</button></div>` : ''}${items}
      <div class="row"><button class="btn" id="cOk" ${unsure ? 'disabled' : ''}>${esc(unsure ? t('pick_amount') : t('confirm'))}</button>
      <button class="btn ghost" id="cEdit">${esc(editing ? t('done_editing') : t('edit'))}</button>
      <button class="btn ghost" id="cAgain">${esc(t('speak_again'))}</button>
      <button class="btn danger" id="cNo">${esc(t('discard'))}</button></div>`;
  }
  let sayClarify = '';

  $('#pending').addEventListener('click', async (e) => {
    const b = e.target.closest('button'); if (!b) return;
    if (b.dataset.opt !== undefined) {
      const it = pending[+b.dataset.opt]; it.amount = Number(b.dataset.val); it.uncertain = false; it.options = [];
      renderPending(); speak(t('confirm'), lang); return;
    }
    if (b.dataset.del !== undefined) { pending.splice(+b.dataset.del, 1); renderPending(); return; }
    if (b.id === 'cEdit') { editing = !editing; renderPending(); return; }
    if (b.id === 'cNo') { pending = []; sayText = ''; renderPending(); return; }
    if (b.id === 'cAgain') { pending = []; renderPending(); toggleMic(); return; }
    if (b.id === 'replay') { speak(sayClarify || sayText, lang); return; }
    if (b.id === 'cOk') await confirmPending();
  });
  $('#pending').addEventListener('change', (e) => {
    const el = e.target; if (el.dataset.i === undefined) return;
    const it = pending[+el.dataset.i]; const f = el.dataset.f; let v = el.value;
    if (f === 'amount' || f === 'minutes') { v = v === '' ? null : Number(v); if (f === 'amount') { it.uncertain = false; it.options = []; } }
    if (f === 'platform' && v === '') v = null;
    if (f === 'at' && v === '') v = null;
    it[f] = v;
    if (f === 'type') {
      if (v === 'expense' && !it.category) it.category = 'other';
      if (v === 'wait' && !it.minutes) it.minutes = 10;
      if (v !== 'wait') it.minutes = null;
      if (v !== 'expense') it.category = v === 'fine' ? 'fine' : null;
      if (v === 'wait') it.amount = null;
    }
    renderPending();
  });

  async function confirmPending() {
    const bad = pending.find((p) => (MONEY_TYPES.includes(p.type) && !(p.amount > 0)) || (p.type === 'wait' && !(p.minutes > 0)));
    if (bad) { editing = true; renderPending(); toast(t('pick_amount'), 'warn'); return; }
    const body = pending.map(({ type, amount, category, platform, minutes, note, at }) => ({ type, amount, category, platform, minutes, note, at }));
    try {
      const r = await api('/api/save', { method: 'POST', body: { items: body, lang: SPEECH_LANG[lang] } });
      if (r.saved) { toast(t('saved_n', { n: r.saved })); if (window.FX) window.FX.celebrate(); }
      (r.messages || []).forEach((m) => toast(m.text, m.kind));
      if (r.payout) showPayout(r.payout);
      pending = []; sayText = ''; sayClarify = ''; renderPending();
      $('#transcript').textContent = '';
      await refresh();
      const kpi = $('.kpi.big'); if (kpi) kpi.scrollIntoView({ behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth', block: 'center' });
    } catch (e) { toast(e.message, 'warn'); }
  }

  // ---------------------------------------------------------------- answer card
  function renderAnswer() {
    const box = $('#answer');
    if (!lastAnswer) { box.hidden = true; return; }
    box.hidden = false;
    box.innerHTML = `<h2>${esc(t('answer'))}</h2><p class="big">${esc(lastAnswer.text)}</p><button class="btn ghost small" id="aPlay">${esc(t('replay'))}</button>`;
    $('#aPlay').onclick = () => speak(lastAnswer.text, lastAnswer.lang);
  }

  // ---------------------------------------------------------------- voice in
  let failStreak = 0; let aiFails = 0; let aiOff = false; let recState = null;
  const aiAudio = () => !!(cfg.ai && cfg.ai.audio) && !aiOff && !!(navigator.mediaDevices && navigator.mediaDevices.getUserMedia) && !!(window.AudioContext || window.webkitAudioContext);
  function updateAiPill() {
    const el = $('#aiPill'); if (!el) return;
    const avail = !!(cfg.ai && cfg.ai.audio); const on = aiAudio();
    el.classList.toggle('on', on); el.disabled = !avail; el.setAttribute('aria-pressed', on ? 'true' : 'false');
    el.querySelector('span').textContent = t(on ? 'ai_on' : (avail ? 'ai_browser' : 'ai_off'));
  }
  if (window.speechSynthesis) { speechSynthesis.addEventListener('voiceschanged', () => updateVoiceNote()); setTimeout(() => updateVoiceNote(), 700); }
  function updateVoiceNote() {
    const el = $('#voiceNote'); if (!el) return;
    const loaded = !!(window.speechSynthesis && speechSynthesis.getVoices().length);
    let key = '';
    if (loaded && lang !== 'en') {
      const has = !!voiceFor(lang);
      key = lang === 'te' ? (has ? 'vn_te_yes' : 'vn_te_no') : (has ? '' : 'vn_other_no');
    } else if (!loaded && lang === 'te') key = 'vn_te_no';  // voices not listed yet: be cautious, never promise a voice
    el.hidden = !key; el.textContent = key ? t(key) : '';
    el.classList.toggle('ok', key === 'vn_te_yes');
  }
  function busy(on) { $('#mic').classList.toggle('busy', on); }
  const INDIC = { '०': 0, '१': 1, '२': 2, '३': 3, '४': 4, '५': 5, '६': 6, '७': 7, '८': 8, '९': 9, '౦': 0, '౧': 1, '౨': 2, '౩': 3, '౪': 4, '౫': 5, '౬': 6, '౭': 7, '౮': 8, '౯': 9 };
  const firstNumber = (txt) => {
    const m = String(txt || '').replace(/[०-९౦-౯]/g, (c) => INDIC[c]).replace(/(\d),(\d)/g, '$1$2').match(/\d+(?:\.\d+)?/);
    return m ? Number(m[0]) : null;
  };
  function hideHeard() { const h = $('#heard'); if (h) { h.hidden = true; h.innerHTML = ''; } }
  function showHeard(txt, silent) {
    const h = $('#heard'); const n = firstNumber(txt);
    let html = `<h2>${esc(t('heard_h'))}</h2>`;
    if (silent || !txt) html += `<p class="big">${esc(t('heard_none'))}</p>`;
    else {
      html += `<p class="said">${esc(t('heard_said'))} <q>${esc(txt)}</q></p>`;
      if (n && n > 0) {
        html += `<p class="hint">${esc(t('heard_pick', { n: inr(n) }))}</p><div class="opts">` +
          ['earning', 'expense', 'tip'].map((k) => `<button type="button" class="btn small ${k === 'earning' ? '' : 'ghost'}" data-quick="${k}" data-n="${n}">${esc(t('ty_' + k))} ${inr(n)}</button>`).join('') + '</div>';
      } else html += `<p class="hint">${esc(t('heard_help'))}</p>`;
    }
    html += `<div class="row" style="margin-top:12px"><button type="button" class="btn ghost small" data-again="1">${esc(t('speak_again'))}</button></div>`;
    h.innerHTML = html; h.hidden = false;
    if (failStreak === 0 && txt) speak(t('not_understood'), lang);
    failStreak += 1;
  }
  $('#heard').addEventListener('click', (e) => {
    const b = e.target.closest('button'); if (!b) return;
    if (b.dataset.quick) {
      pending = [{ type: b.dataset.quick, amount: Number(b.dataset.n), category: b.dataset.quick === 'expense' ? 'other' : null, platform: null, minutes: null, note: null, at: null, uncertain: false, options: [] }];
      editing = false; sayText = ''; sayClarify = ''; hideHeard(); renderPending();
    } else if (b.dataset.again) { hideHeard(); toggleMic(); }
  });

  function applyParsed(r, heardText) {
    hideHeard();
    if (r.transcript) $('#transcript').textContent = '“' + r.transcript + '”';
    if (r.ai_error) toast(r.ai_error, 'info');
    if (r.answer) {
      failStreak = 0; pending = []; renderPending(); lastAnswer = r.answer; renderAnswer(); speak(r.answer.text, r.answer.lang);
    } else if (r.items.length) {
      failStreak = 0; pending = r.items; editing = false; sayText = r.readback; sayClarify = r.clarify || '';
      renderPending(); speak(r.clarify || r.readback, r.lang);
    } else {
      pending = []; renderPending(); showHeard(r.transcript !== undefined ? r.transcript : heardText, false);
    }
    const target = r.answer ? $('#answer') : (r.items.length ? $('#pending') : $('#heard'));
    if (target && !target.hidden) setTimeout(() => target.scrollIntoView({ behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth', block: 'start' }), 120);
  }
  async function handleText(text, conf, alts) {
    text = (text || '').trim(); if (!text) return;
    $('#transcript').textContent = '“' + text + '”';
    setStatus(t('thinking')); busy(true); lastAnswer = null; renderAnswer(); hideHeard();
    try {
      const r = await api('/api/parse', { method: 'POST', body: { text, lang: SPEECH_LANG[lang], confidence: conf, alternatives: alts || [] } });
      applyParsed(r, text);
    } catch (e) { toast(e.message, 'warn'); }
    busy(false); setStatus(t('tap_to_speak'));
  }

  // ---- AI voice: record in the browser, send 16 kHz WAV, let Gemini understand any language mix
  function downsample(buf, from, to) {
    if (from <= to) return buf;
    const r = from / to; const n = Math.floor(buf.length / r); const out = new Float32Array(n); let pos = 0;
    for (let i = 0; i < n; i++) {
      const next = Math.min(buf.length, Math.floor((i + 1) * r)); let sum = 0; let c = 0;
      for (let j = pos; j < next; j++) { sum += buf[j]; c++; }
      out[i] = c ? sum / c : 0; pos = next;
    }
    return out;
  }
  function wavBase64(f32, rate) {
    let peak = 0; for (let i = 0; i < f32.length; i++) peak = Math.max(peak, Math.abs(f32[i]));
    const gain = peak > 0.002 ? Math.min(8, 0.9 / peak) : 1;
    const buf = new ArrayBuffer(44 + f32.length * 2); const v = new DataView(buf);
    const w = (o, str) => { for (let i = 0; i < str.length; i++) v.setUint8(o + i, str.charCodeAt(i)); };
    w(0, 'RIFF'); v.setUint32(4, 36 + f32.length * 2, true); w(8, 'WAVE'); w(12, 'fmt '); v.setUint32(16, 16, true);
    v.setUint16(20, 1, true); v.setUint16(22, 1, true); v.setUint32(24, rate, true); v.setUint32(28, rate * 2, true);
    v.setUint16(32, 2, true); v.setUint16(34, 16, true); w(36, 'data'); v.setUint32(40, f32.length * 2, true);
    for (let i = 0; i < f32.length; i++) { const x = Math.max(-1, Math.min(1, f32[i] * gain)); v.setInt16(44 + i * 2, x < 0 ? x * 0x8000 : x * 0x7fff, true); }
    const bytes = new Uint8Array(buf); let bin = '';
    for (let i = 0; i < bytes.length; i += 0x8000) bin += String.fromCharCode.apply(null, bytes.subarray(i, i + 0x8000));
    return btoa(bin);
  }
  function setMicOn(on) {
    listening = on; $('#mic').classList.toggle('on', on); $('#mic').setAttribute('aria-pressed', on ? 'true' : 'false');
    const wv = $('#wave'); if (wv) { wv.classList.toggle('show', on); if (!on) wv.classList.remove('live'); }
    if (!on) { $('#mic').style.removeProperty('--lvl'); $$('#wave i').forEach((b) => b.style.removeProperty('--h')); }
  }
  const WORKLET_SRC = "class BkRec extends AudioWorkletProcessor{process(i){const c=i[0]&&i[0][0];if(c)this.port.postMessage(c.slice(0));return true}}registerProcessor('bk-rec',BkRec)";
  async function recorderNode(ctx, onChunk) {
    if (ctx.audioWorklet && window.AudioWorkletNode) {
      try {
        const url = URL.createObjectURL(new Blob([WORKLET_SRC], { type: 'text/javascript' }));
        await ctx.audioWorklet.addModule(url); URL.revokeObjectURL(url);
        const n = new AudioWorkletNode(ctx, 'bk-rec', { numberOfInputs: 1, numberOfOutputs: 1, channelCount: 1 });
        n.port.onmessage = (e) => onChunk(e.data); return n;
      } catch (e) { /* older browsers: fall through to ScriptProcessor */ }
    }
    const p = ctx.createScriptProcessor(4096, 1, 1);
    p.onaudioprocess = (ev) => onChunk(new Float32Array(ev.inputBuffer.getChannelData(0))); return p;
  }
  async function startAiRecording() {
    try { speechSynthesis.cancel(); } catch (e) { /* ignore */ }
    const AC = window.AudioContext || window.webkitAudioContext;
    const ctx = new AC(); // created inside the tap so iOS/Safari allows audio
    let stream;
    try { stream = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true, channelCount: 1 } }); }
    catch (e) { try { ctx.close(); } catch (x) { /* ignore */ } const m = t(e && e.name === 'NotFoundError' ? 'no_mic' : 'mic_blocked'); setStatus(m); toast(m, 'warn'); return; }
    try { await ctx.resume(); } catch (e) { /* ignore */ }
    const src = ctx.createMediaStreamSource(stream); const an = ctx.createAnalyser(); an.fftSize = 128; an.smoothingTimeConstant = 0.55;
    const st = { stream, ctx, proc: null, an, chunks: [], t0: performance.now(), spokeAt: 0, lastLoud: 0, floor: 0.012, raf: 0, done: false };
    st.proc = await recorderNode(ctx, (c) => { if (!st.done) st.chunks.push(c); });
    const mute = ctx.createGain(); mute.gain.value = 0;
    src.connect(an); src.connect(st.proc); st.proc.connect(mute); mute.connect(ctx.destination);
    const td = new Uint8Array(an.fftSize); const fd = new Uint8Array(an.frequencyBinCount); const bars = $$('#wave i');
    const loop = () => {
      if (st.done) return;
      const now = performance.now(); an.getByteTimeDomainData(td); an.getByteFrequencyData(fd);
      let sum = 0; for (let i = 0; i < td.length; i++) { const x = (td[i] - 128) / 128; sum += x * x; }
      const rms = Math.sqrt(sum / td.length);
      if (now - st.t0 < 350) st.floor = Math.max(st.floor, Math.min(0.05, rms * 1.6));
      const thr = Math.max(0.02, st.floor * 2.2);
      if (rms > thr) { st.lastLoud = now; if (!st.spokeAt) st.spokeAt = now; }
      $('#mic').style.setProperty('--lvl', Math.min(1, rms * 7).toFixed(3));
      bars.forEach((b, i) => { const bin = fd[Math.min(fd.length - 1, 2 + i * 3)] / 255; b.style.setProperty('--h', (6 + bin * 30).toFixed(1) + 'px'); });
      if (st.spokeAt && now - st.lastLoud > 1500 && now - st.spokeAt > 700) return stopAiRecording(false);
      if (now - st.t0 > 15000) return stopAiRecording(false);
      if (!st.spokeAt && now - st.t0 > 8000) return stopAiRecording(false);
      st.raf = requestAnimationFrame(loop);
    };
    recState = st; setMicOn(true); $('#wave').classList.add('live'); setStatus(t('listening')); $('#transcript').textContent = t('tap_done'); hideHeard();
    st.raf = requestAnimationFrame(loop);
  }
  async function stopAiRecording(manual) {
    const st = recState; if (!st || st.done) return; st.done = true; recState = null; cancelAnimationFrame(st.raf);
    const rate = st.ctx.sampleRate; const spoke = !!st.spokeAt || manual;
    try { st.proc.disconnect(); st.stream.getTracks().forEach((x) => x.stop()); st.ctx.close(); } catch (e) { /* ignore */ }
    setMicOn(false);
    const total = st.chunks.reduce((a, c) => a + c.length, 0);
    if (!spoke || total / rate < 0.45) { $('#transcript').textContent = ''; setStatus(t('tap_to_speak')); showHeard('', true); return; }
    const all = new Float32Array(total); let o = 0; st.chunks.forEach((c) => { all.set(c, o); o += c.length; });
    const pcm = downsample(all, rate, 16000);
    setStatus(t('thinking')); busy(true); lastAnswer = null; renderAnswer(); $('#transcript').textContent = t('crafting');
    try {
      const r = await api('/api/parse_audio', { method: 'POST', body: { audio_b64: wavBase64(pcm, Math.min(rate, 16000)), lang: SPEECH_LANG[lang] } });
      aiFails = 0; applyParsed(r, '');
    } catch (e) {
      $('#transcript').textContent = ''; toast(t('ai_fail', { m: e.message }), 'warn'); aiFails += 1;
      if (aiFails >= 2) { aiOff = true; toast(t('ai_back'), 'info'); updateAiPill(); }
    }
    busy(false); setStatus(t('tap_to_speak'));
  }

  function toggleMic() {
    if (recState) { stopAiRecording(true); return; }
    if (listening && rec) { rec.stop(); return; }
    if (aiAudio()) { startAiRecording(); return; }
    const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SR) { setStatus(t('no_speech')); toast(t('no_speech'), 'warn'); $('#typed').focus(); return; }
    try { speechSynthesis.cancel(); } catch (e) { /* ignore */ }
    rec = new SR(); rec.lang = SPEECH_LANG[lang]; rec.interimResults = true; rec.maxAlternatives = 3; rec.continuous = false;
    let finalAlts = null; let failed = false;
    rec.onstart = () => { setMicOn(true); setStatus(t('listening')); $('#transcript').textContent = ''; hideHeard(); };
    rec.onresult = (e) => {
      let interim = '';
      for (let i = e.resultIndex; i < e.results.length; i++) {
        const res = e.results[i];
        if (res.isFinal) finalAlts = Array.from(res).map((a) => ({ text: a.transcript.trim(), confidence: a.confidence }));
        else interim += res[0].transcript;
      }
      if (!finalAlts) $('#transcript').textContent = interim;
    };
    rec.onerror = (e) => {
      failed = true;
      const map = { 'not-allowed': 'mic_blocked', 'service-not-allowed': 'mic_blocked', 'no-speech': 'no_speech_heard', 'audio-capture': 'no_mic', network: 'net_err' };
      const msg = t(map[e.error] || 'speech_err'); setStatus(msg); toast(msg, 'warn');
    };
    rec.onend = () => {
      setMicOn(false);
      if (finalAlts && finalAlts[0] && finalAlts[0].text) {
        const c = finalAlts[0].confidence; handleText(finalAlts[0].text, c > 0 ? c : null, finalAlts);
      } else if (!failed) { setStatus(t('no_speech_heard')); showHeard('', true); }
    };
    try { rec.start(); } catch (e) { setStatus(t('speech_err')); }
  }

  // ---------------------------------------------------------------- dashboard
  let lastSummary = null;
  function renderSummary(s) {
    lastSummary = s;
    $('#demoBanner').hidden = !s.has_demo;
    $('#includesDemo').hidden = !s.includes_demo;
    $('#kNet').textContent = inr(s.net); $('#kNet').parentElement.classList.toggle('neg', s.net < 0);
    $('#kNetSub').textContent = s.period === 'today' || s.period === 'week' ? t('p_' + s.period) : s.period;
    $('#kGross').textContent = inr(s.gross); $('#kCost').textContent = inr(s.costs);
    $('#kHourly').textContent = s.hourly != null ? inr(s.hourly) : '–';
    $('#kHours').textContent = s.hours > 0 ? `${s.hours.toFixed(1)} h ${t('worked')}` : t('no_hours');
    $('#kOrders').textContent = s.orders; $('#kWait').textContent = `${s.wait_minutes} ${t('min')}`;
    // target (always about today)
    const pct = s.target ? Math.min(100, s.target_progress || 0) : 0;
    $('#tText').textContent = s.target ? `${inr(s.today_net)} / ${inr(s.target)} (${s.target_progress}%)` : t('no_target');
    $('#tBar').style.width = pct + '%'; $('#tBar').classList.toggle('done', pct >= 100);
    // shift
    const open = s.open_shift;
    let html = open ? `<b>${esc(t('shift_running'))} ${esc(clock(open.start_ts))}</b> (${esc(dur(s.now - open.start_ts))})` : esc(t('no_shift'));
    if (s.shifts && s.shifts.length) {
      html += '<br><small>' + s.shifts.slice(-7).map((x) => `${esc(dayLabel(x.start_ts))} ${esc(clock(x.start_ts))} – ${x.end_ts ? esc(clock(x.end_ts)) : '…'}`).join(' · ') + `<br>${esc(t('working_total'))}: <b>${s.hours.toFixed(1)} h</b></small>`;
    }
    $('#shiftInfo').innerHTML = html;
    $('#startShift').disabled = !!open; $('#endShift').disabled = !open;
    renderCharts(s); renderRecords(s);
  }
  function renderCharts(s) {
    const max = Math.max(1, ...s.daily.map((d) => Math.max(d.net, 0)));
    $('#chartDaily').innerHTML = s.daily.map((d) => {
      const h = Math.max(3, Math.round((Math.abs(d.net) / max) * 120));
      return `<div class="col"><em>${d.net < 0 ? '-' : ''}${Math.abs(d.net)}</em><i class="${d.net < 0 ? 'neg' : ''}" style="height:${h}px"></i><span>${esc(d.label)}</span></div>`;
    }).join('');
    const total = Object.values(s.by_group).reduce((a, b) => a + b, 0);
    $('#chartExp').innerHTML = Object.entries(s.by_group).map(([g, v]) =>
      `<div class="hb"><span>${esc(t('g_' + g))}</span><div><i style="width:${total ? (v / total) * 100 : 0}%"></i></div><b>${inr(v)}</b></div>`).join('');
    const pl = Object.entries(s.by_platform); const pmax = Math.max(1, ...pl.map((x) => x[1]));
    $('#chartPlat').innerHTML = pl.length ? pl.map(([p, v]) =>
      `<div class="hb p"><span>${esc(p)}</span><div><i style="width:${(v / pmax) * 100}%"></i></div><b>${inr(v)}</b></div>`).join('') : `<div class="empty">${esc(t('no_data'))}</div>`;
  }
  function renderRecords(s) {
    const list = $('#records');
    if (!s.entries.length) { list.innerHTML = `<li class="empty">${esc(t('no_data'))}</li>`; return; }
    list.innerHTML = s.entries.map((e) => {
      const isCost = e.kind === 'expense' || e.kind === 'fine';
      let label = t('ty_' + e.kind); if (e.kind === 'expense' && e.category) label += ' · ' + t('cat_' + e.category);
      const sub = [dayLabel(e.ts) + ' ' + clock(e.ts), e.platform].filter(Boolean).map(esc).join(' · ') + (e.demo ? ` <span class="tag">${esc(t('sample_tag'))}</span>` : '');
      const val = e.kind === 'wait' ? `${e.minutes} ${t('min')}` : (isCost ? '-' : '+') + inr(e.amount);
      return `<li class="rec"><div>${esc(label)}<small>${sub}</small></div><b class="${e.kind === 'wait' ? '' : isCost ? 'minus' : 'plus'}">${esc(val)}</b>
        <button data-edit="${e.id}" aria-label="Edit">${IC.edit}</button><button data-del="${e.id}" aria-label="Delete">${IC.x}</button></li>`;
    }).join('');
  }
  async function refresh() {
    try { renderSummary(await api('/api/summary?period=' + encodeURIComponent(period))); } catch (e) { toast(e.message, 'warn'); }
    try { reminders = await api('/api/reminders'); renderReminders(); } catch (e) { /* ignore */ }
  }

  // ---------------------------------------------------------------- record edit/delete
  $('#records').addEventListener('click', async (e) => {
    const b = e.target.closest('button'); if (!b) return;
    if (b.dataset.del) {
      if (!confirm(t('confirm_delete'))) return;
      try { await api('/api/entries/' + b.dataset.del, { method: 'DELETE' }); await refresh(); } catch (err) { toast(err.message, 'warn'); }
    } else if (b.dataset.edit) {
      const en = lastSummary.entries.find((x) => String(x.id) === b.dataset.edit); if (!en) return;
      const dlg = $('#editDlg'); dlg.dataset.id = en.id; dlg.dataset.kind = en.kind;
      $('#eAmt').value = en.amount || ''; $('#eMin').value = en.minutes || '';
      $('#eCat').value = en.category && CATS.includes(en.category) ? en.category : 'other'; $('#ePlat').value = en.platform || '';
      $('#eAmt').parentElement.hidden = en.kind === 'wait'; $('#eMinWrap').hidden = en.kind !== 'wait';
      $('#eCatWrap').hidden = en.kind !== 'expense'; $('#ePlatWrap').hidden = !['earning', 'incentive', 'tip'].includes(en.kind);
      dlg.showModal();
    }
  });
  $('#editDlg').addEventListener('close', async () => {
    const dlg = $('#editDlg'); if (dlg.returnValue !== 'save') return;
    const kind = dlg.dataset.kind; const body = {};
    if (kind === 'wait') body.minutes = Number($('#eMin').value);
    else body.amount = Number($('#eAmt').value);
    if (kind === 'expense') body.category = $('#eCat').value;
    if (['earning', 'incentive', 'tip'].includes(kind) && $('#ePlat').value) body.platform = $('#ePlat').value;
    try { await api('/api/entries/' + dlg.dataset.id, { method: 'PATCH', body }); await refresh(); } catch (e) { toast(e.message, 'warn'); }
  });

  // ---------------------------------------------------------------- reminders
  function renderReminders() {
    const list = $('#remList');
    list.innerHTML = reminders.length ? reminders.map((r) => {
      const when = r.days_left < 0 ? t('overdue', { n: -r.days_left }) : r.days_left === 0 ? t('today_due') : t('in_days', { n: r.days_left });
      const name = r.label || t('rk_' + r.kind);
      return `<li class="rec rem ${r.due_soon ? 'soon' : ''}"><div><b>${esc(name)}</b><small>${esc(r.due_date)} · ${esc(hhmm12(r.remind_time))}${r.demo ? ` <span class="tag">${esc(t('sample_tag'))}</span>` : ''}</small></div><b>${esc(when)}</b><button data-rdel="${r.id}" aria-label="Delete">${IC.x}</button></li>`;
    }).join('') : `<li class="empty">${esc(t('no_data'))}</li>`;
    const soon = reminders.filter((r) => r.due_soon);
    const banner = $('#dueBanner');
    banner.hidden = !soon.length;
    banner.textContent = soon.slice(0, 2).map((r) => t('due_banner', {
      what: r.label || t('rk_' + r.kind),
      when: r.days_left < 0 ? t('overdue', { n: -r.days_left }) : r.days_left === 0 ? t('today_due') : t('in_days', { n: r.days_left }),
    })).join('  ·  ');
  }
  $('#remList').addEventListener('click', async (e) => {
    const b = e.target.closest('button[data-rdel]'); if (!b) return;
    try { await api('/api/reminders/' + b.dataset.rdel, { method: 'DELETE' }); await refresh(); } catch (err) { toast(err.message, 'warn'); }
  });
  $('#remForm').addEventListener('submit', async (e) => {
    e.preventDefault();
    try {
      await api('/api/reminders', { method: 'POST', body: { kind: $('#remKind').value, due_date: $('#remDate').value, remind_time: $('#remTime').value, lead_days: Number($('#remLead').value) } });
      $('#remDate').value = ''; await refresh();
    } catch (err) { toast(err.message, 'warn'); }
  });
  $('#notifBtn').addEventListener('click', async () => {
    if (!('Notification' in window)) { toast('Notifications are not supported in this browser.', 'info'); return; }
    const p = await Notification.requestPermission(); toast(p === 'granted' ? 'OK' : 'Blocked', p === 'granted' ? 'ok' : 'warn');
  });
  function notifyDue() {
    if (!('Notification' in window) || Notification.permission !== 'granted') return;
    const now = new Date(); const hm = String(now.getHours()).padStart(2, '0') + ':' + String(now.getMinutes()).padStart(2, '0');
    const key = now.toDateString();
    reminders.filter((r) => r.due_soon && hm >= r.remind_time).forEach((r) => {
      const k = 'bk_notified_' + r.id; if (store.get(k) === key) return; store.set(k, key);
      const when = r.days_left < 0 ? t('overdue', { n: -r.days_left }) : r.days_left === 0 ? t('today_due') : t('in_days', { n: r.days_left });
      try { new Notification('BolKamai', { body: `${r.label || t('rk_' + r.kind)}: ${when}` }); } catch (e) { /* ignore */ }
    });
  }

  // ---------------------------------------------------------------- payout reconciliation
  function showPayout(p) {
    const box = $('#payOut'); box.hidden = false; box.className = 'payOut ' + p.status;
    box.textContent = t('pay_' + p.status, { rec: inr(p.recorded), diff: inr(Math.abs(p.diff)) }) + (p.platform ? ` (${p.platform})` : '');
  }
  $('#payForm').addEventListener('submit', async (e) => {
    e.preventDefault();
    try { showPayout(await api('/api/payout', { method: 'POST', body: { amount: Number($('#payAmt').value), platform: $('#payPlat').value || null } })); }
    catch (err) { toast(err.message, 'warn'); }
  });

  // ---------------------------------------------------------------- wiring
  function updateStatementLinks() {
    const d = $('#stDays').value;
    $('#stView').href = `/api/statement?days=${d}`;
    $('#stDl').href = `/api/statement?days=${d}&download=true`; $('#stDl').setAttribute('download', 'bolkamai-self-recorded-income-statement.html');
    $('#stCsv').href = `/api/export.csv?days=${d}`;
  }
  async function quickSave(items) {
    try {
      const r = await api('/api/save', { method: 'POST', body: { items, lang: SPEECH_LANG[lang] } });
      (r.messages || []).forEach((m) => toast(m.text, m.kind)); await refresh();
    } catch (e) { toast(e.message, 'warn'); }
  }
  function init() {
    $('#lang').value = lang;
    $('#lang').addEventListener('change', (e) => { lang = e.target.value; store.set('bk_lang', lang); const go = () => applyI18n(); if (document.startViewTransition && !matchMedia('(prefers-reduced-motion: reduce)').matches) document.startViewTransition(go); else go(); });
    $('#aiTest').addEventListener('click', async () => { const b = $('#aiTest'); b.disabled = true; b.textContent = t('ai_testing'); try { const r = await api('/api/ai/test', { method: 'POST' }); $('#aiMsg').textContent = r.message; $('#aiMsg').className = 'hint ' + (r.ok ? 'okmsg' : 'badmsg'); if (r.ok) { aiOff = false; aiFails = 0; } } catch (e) { $('#aiMsg').textContent = e.message; } b.disabled = false; b.textContent = t('ai_test'); updateAiPill(); });
    $('#mic').addEventListener('click', toggleMic);
    $('#typeForm').addEventListener('submit', (e) => { e.preventDefault(); const v = $('#typed').value; $('#typed').value = ''; handleText(v, null, []); });
    $('#examples').addEventListener('click', (e) => {
      const c = e.target.closest('.chip'); if (!c) return;
      if (c.dataset.sim) { handleText('petrol forty', 0.55, [{ text: 'petrol forty', confidence: 0.55 }, { text: 'petrol 40', confidence: 0.5 }, { text: 'petrol 140', confidence: 0.4 }]); return; }
      handleText(c.textContent, null, []);
    });
    $('#aiPill').addEventListener('click', () => {
      if (!(cfg.ai && cfg.ai.audio)) return;
      aiOff = !aiOff; aiFails = 0; updateAiPill(); toast(t(aiOff ? 'ai_browser' : 'ai_on'), 'info');
    });
    $$('.tab').forEach((b) => b.addEventListener('click', () => { period = b.dataset.period; $('#dayPick').value = ''; $$('.tab').forEach((x) => x.classList.toggle('on', x === b)); refresh(); }));
    $('#dayPick').addEventListener('change', (e) => { if (!e.target.value) return; period = e.target.value; $$('.tab').forEach((x) => x.classList.remove('on')); refresh(); });
    $('#startShift').addEventListener('click', () => quickSave([{ type: 'start_shift' }]));
    $('#endShift').addEventListener('click', () => quickSave([{ type: 'end_shift' }]));
    $('#targetForm').addEventListener('submit', (e) => { e.preventDefault(); const v = Number($('#targetIn').value); if (v > 0) { quickSave([{ type: 'set_target', amount: v }]); $('#targetIn').value = ''; } });
    $('#addManual').addEventListener('click', () => { pending = [{ type: 'earning', amount: null, category: null, platform: null, minutes: null, note: null, at: null, uncertain: false, options: [] }]; editing = true; sayText = ''; sayClarify = ''; renderPending(); $('#pending').scrollIntoView({ behavior: 'smooth' }); });
    $('#stDays').addEventListener('change', updateStatementLinks); updateStatementLinks();
    $('#loadDemo').addEventListener('click', async () => { await api('/api/demo/seed', { method: 'POST' }); await refresh(); });
    $('#clearDemo').addEventListener('click', async () => { await api('/api/demo/clear', { method: 'POST' }); await refresh(); });
    $('#resetAll').addEventListener('click', async () => { if (confirm(t('confirm_reset'))) { await api('/api/reset', { method: 'POST' }); await refresh(); } });
    applyI18n(); refresh(); setInterval(notifyDue, 60000);
    if ('speechSynthesis' in window) speechSynthesis.onvoiceschanged = () => {};
  }
  fetch('/api/config').then((r) => r.json()).then((c) => { cfg = c; }).catch(() => {}).finally(init);
})();
