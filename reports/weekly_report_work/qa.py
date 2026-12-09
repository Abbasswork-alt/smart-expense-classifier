from pathlib import Path
import fitz
from zipfile import ZipFile
b=Path('reports/weekly_report_work')
for name in ['reference','final']:
 p=b/(name+'.pdf')
 if p.exists():
  d=fitz.open(p); print(name,len(d))
  for i,page in enumerate(d):
   page.get_pixmap(matrix=fitz.Matrix(1.4,1.4)).save(str(b/(name+str(i+1)+'.png')))
   print(i+1,page.get_text()[:170],page.get_text()[-170:])
with ZipFile(r'C:/Users/MOH/Downloads/weekly report(Abbass Hamadi).docx') as a, ZipFile('reports/Weekly Report Abbass Hamadi 27 November 2026.docx') as c:
 print('Changed parts:',[k for k in a.namelist() if a.read(k)!=c.read(k)])
