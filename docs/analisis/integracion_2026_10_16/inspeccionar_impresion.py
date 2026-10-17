"""QA de lectura: tamaño A4 e identidad de entradas en los PDF generados por CIMA."""
import json,re,subprocess,unicodedata
from pathlib import Path
from html.parser import HTMLParser
from pypdf import PdfReader

ROOT=Path(__file__).resolve().parents[3]
class TraceIds(HTMLParser):
    def __init__(self):
        super().__init__();self.depth=0;self.column=-1;self.in_cell=False;self.value='';self.ids=[];self.id_column=0;self.titles=[];self.in_title=False;self.title_value=''
    def handle_starttag(self,tag,attrs):
        attrs=dict(attrs)
        if tag=='span' and 'eq-title' in attrs.get('class','').split():self.in_title=True;self.title_value=''
        if tag=='table':
            if self.depth:self.depth+=1
            elif 'trace-print' in attrs.get('class','').split():self.depth=1;self.id_column=1 if 'trace-7' in attrs.get('class','').split() else 0
        if self.depth==1:
            if tag=='tr':self.column=-1
            if tag=='td':self.column+=1;self.in_cell=True;self.value=''
    def handle_data(self,data):
        if self.in_cell:self.value+=data
        if self.in_title:self.title_value+=data
    def handle_endtag(self,tag):
        if tag=='span' and self.in_title:self.titles.append(self.title_value.strip());self.in_title=False
        if tag=='td' and self.in_cell:
            if self.column==self.id_column:self.ids.append(self.value.strip())
            self.in_cell=False
        if tag=='table' and self.depth:self.depth-=1

def normalize(text):return ''.join(unicodedata.normalize('NFKC',text).split())

def main():
    result={}
    for name in ['aislada_ALT-001','combinada_COMB-008','viga','conectada_recomendada']:
        stem=ROOT/'ui/e2e/salida'/('api_memoria_'+name)
        pdf=stem.with_suffix('.pdf');html=stem.with_suffix('.html')
        info=subprocess.check_output(['pdfinfo',str(pdf)],text=True,encoding='utf-8',errors='replace')
        pages=int(re.search(r'^Pages:\s*(\d+)',info,re.M)[1])
        assert 'A4' in re.search(r'^Page size:.*$',info,re.M)[0]
        parser=TraceIds();parser.feed(html.read_text(encoding='utf-8-sig'))
        text='\n'.join(page.extract_text() or '' for page in PdfReader(pdf).pages)
        absent=[id for id in parser.ids if normalize(id) not in normalize(text)]
        assert not absent,(name,absent)
        assert parser.ids or parser.titles,name
        missing_titles=[title for title in parser.titles if normalize(title) not in normalize(text)]
        assert not missing_titles,(name,missing_titles)
        result[name]={'pages':pages,'A4':True,'trace_ids_checked':len(parser.ids),'missing_ids':absent,'trace_titles_checked':len(parser.titles),'missing_titles':missing_titles,
                      'scope':'Presencia de identificadores; no reconstruye ni certifica el cálculo. Aislada contrasta títulos de entradas del renderer; las otras tres contrastan IDs de traza.'}
    out=Path(__file__).with_name('pdf_integridad.json');out.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(result,ensure_ascii=True))
if __name__=='__main__':main()
