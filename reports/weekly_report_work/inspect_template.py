from zipfile import ZipFile
from lxml import etree as E
z=ZipFile(r'C:/Users/MOH/Downloads/weekly report(Abbass Hamadi).docx')
n={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
r=E.fromstring(z.read('word/document.xml'))
for i,p in enumerate(r.xpath('//w:p',namespaces=n)):
 t=''.join(p.xpath('.//w:t/text()',namespaces=n))
 print(i,repr(t))
print('SECTIONS', [E.tostring(s).decode() for s in r.xpath('//w:sectPr',namespaces=n)])
