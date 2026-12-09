from zipfile import ZipFile
from lxml import etree as E
from pathlib import Path
from copy import deepcopy
import hashlib,json
base=Path(__file__).resolve().parent
src=Path(r'C:/Users/MOH/Downloads/weekly report(Abbass Hamadi).docx')
z=ZipFile(src); n={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
r=E.fromstring(z.read('word/document.xml')); ps=r.xpath('//w:p',namespaces=n)
inventory={a.filename:{'size':a.file_size,'sha256':hashlib.sha256(z.read(a)).hexdigest()} for a in z.infolist()}
(base/'package_inventory.json').write_text(json.dumps(inventory,indent=2))
(base/'artifact.md').write_text('''# Weekly report template contract
Reference: C:/Users/MOH/Downloads/weekly report(Abbass Hamadi).docx
SHA256: '''+hashlib.sha256(src.read_bytes()).hexdigest()+'''
One section, US Letter portrait, 1 inch top/bottom, 0.75 inch left/right. Header/footer 0.5 inch. First page distinct. Preserve cover artwork and company/address block, all drawings, rules, styles, relationships, numbering and section XML. Body is Times New Roman 12pt, 1.0 line spacing with 5pt before/after. Title is bold 18pt; section labels are bold 13.5pt. Preserve paragraph/run properties and list numbering. No tables. Cover content control is preserve-only.
Slots in word/document.xml by global paragraph index: 12 report title/date; 13 focus (keep bold label); 16-17 completed-task bullets (clone 16 as required); 20-21 challenge/learning; 24-25 planned-task bullets (clone 24 as required); 29 support statement. Retain all other text and package parts. Clones omit duplicate paragraph IDs and drawings; last original list paragraph retains its rule. Capacity can flow to another page without font or margin changes. Content order remains source-derived. Package inventory is package_inventory.json. Render reference and final and inspect every page. Rendering unavailable through packaged LibreOffice because Windows bundle contains no soffice; use native Word PDF export as fallback.
''')
def settext(p,text):
 ts=p.xpath('.//w:t',namespaces=n)
 ts[0].text=text; ts[0].set('{http://www.w3.org/XML/1998/namespace}space','preserve')
 for t in ts[1:]:t.text=''
def fill_list(first,last,texts):
 settext(ps[first],texts[0]);settext(ps[last],texts[-1])
 for text in texts[1:-1]:
  p=deepcopy(ps[first])
  for k in list(p.attrib):
   if k.endswith('paraId') or k.endswith('textId'):del p.attrib[k]
  for shape in p.xpath('.//w:pict|.//w:drawing',namespaces=n):shape.getparent().remove(shape)
  settext(p,text);ps[last].addprevious(p)
settext(ps[12],'Weekly Intern Report: [Abbass Hamadi] – End of Week [27/11]')
ts=ps[13].xpath('.//w:t',namespaces=n);ts[1].text=' Improving the Smart Expense Classifier through data corrections, model training, multilingual support, and web and offline Android development.'
fill_list(16,17,[
'Data corrections: Audited everyday predictions, corrected Travel and airport-parking labels, removed conflicting records, and added 343 English expense notes with fixed training, validation, and test splits.',
'GitHub and local setup: Pulled the updated project, restored the MiniLM model and tokenizer, installed missing dependencies, and verified notebook predictions.',
'English training: Compared Logistic Regression, Naive Bayes, and Linear SVM with TF-IDF; tuned and calibrated the SVM and combined its everyday-note predictions with MiniLM.',
'Arabic and mixed text: Preserved Arabic letters during cleaning, normalized vowel marks and elongation, prepared separate datasets, and trained word-and-character classifiers.',
'Unified classifier: Combined bank, English, Arabic, and mixed notes into one dataset and trained a word-and-character TF-IDF Logistic Regression model for seven categories.',
'Evaluation: Recorded 94.6% English, 89.3% Arabic, and 85.7% mixed-note test accuracy. Everyday notes scored 121/133 (91.0%); fresh independent data is still needed.',
'Web dashboard: Updated Streamlit styling, examples, confidence, and explanations; added Unified as the default and resolved stale-server prediction errors.',
'Offline Android: Exported the unified model to TensorFlow Lite, checked agreement with Python on 7,728 test descriptions, and tested and installed the Flutter APK offline.',
'Documentation: Recorded model decisions and evaluation results, and wrote the README for setup, retraining, model export, and mobile installation.'
])
settext(ps[20],'Challenge: Keeping Python, Streamlit, and Android predictions consistent while resolving dependencies, cached imports, and mobile build issues.')
settext(ps[21],'Learning: Understanding model export, multilingual features, grouped evaluation, and why small everyday test sets must be reported separately from bank data.')
fill_list(24,25,[
'Add and compare more models using consistent validation and test data.',
'Update the dashboard with clearer results, model comparisons, and improved usability.',
'Optimize model storage by reviewing artifact sizes, compression, and loading efficiency.',
'Calculate the working cost, including training, inference, storage, and deployment.'
])
settext(ps[29],'If needed, I will reach out. Thank you.')
out=base.parent/'Weekly Report Abbass Hamadi 27 November 2026.docx'
with ZipFile(out,'w') as dest:
 for item in z.infolist():dest.writestr(item,E.tostring(r,xml_declaration=True,encoding='UTF-8',standalone=True) if item.filename=='word/document.xml' else z.read(item))
with ZipFile(out) as f, ZipFile(src) as original:
 assert all(f.read(k)==original.read(k) for k in original.namelist() if k!='word/document.xml')
print(out)
