from ai4bharat.transliteration import XlitEngine
e = XlitEngine(beam_width=10, src_script_type="indic")
out = e.translit_sentence("भेटवार्ताका क्रममा समानुपातिकको बन्दसूचीमा देखिएका समस्या, पार्टी समायोजनको खाका, पार्टीको कामलाई अगाडि बढाउने लगायतका विषयमा छलफल भएको निकटस्थ स्रोतले जानकारी दिएको छ ।",lang_code="ne")
print(out)