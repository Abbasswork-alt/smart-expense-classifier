from zipfile import ZipFile
from pathlib import Path
with ZipFile(r'C:/Users/MOH/Downloads/weekly report(Abbass Hamadi).docx') as a, ZipFile('reports/Weekly Report Abbass Hamadi 27 November 2026.docx') as b:
 print('Changed parts:',[k for k in a.namelist() if a.read(k)!=b.read(k)])
 print('Integrity:',b.testzip())
