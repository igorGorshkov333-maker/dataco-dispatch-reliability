"""Generate the English portfolio PDF from the saved verification output."""
from pathlib import Path
import json, sys
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

base=Path(__file__).parent
verification=json.loads(Path(sys.argv[1]).read_text() if len(sys.argv)>1 else (base/'Verification.json').read_text())
m=verification['metrics']
N,L,D,pct,mean=m['eligible']
W,H=A4
c=Canvas(str(base/'Dispatch_Report.pdf'),pagesize=A4)
c.setTitle('DataCo Dispatch Reliability')
path=Path('/usr/share/fonts/truetype/dejavu')
regular,bold='Helvetica','Helvetica-Bold'
if (path/'DejaVuSans-Bold.ttf').exists():
    pdfmetrics.registerFont(TTFont('FreightRegular',str(path/'DejaVuSans.ttf')))
    pdfmetrics.registerFont(TTFont('FreightBold',str(path/'DejaVuSans-Bold.ttf')))
    regular,bold='FreightRegular','FreightBold'
navy='#10273A'; teal='#087E73'; gray='#40596A'
def text(x,y,t,z=10,b=False,col=navy,right=False):
    c.setFillColor(HexColor(col)); c.setFont(bold if b else regular,z)
    (c.drawRightString if right else c.drawString)(x,y,t)
def box(x,y,w,h,color):
    c.setFillColor(HexColor(color));c.rect(x,y,w,h,fill=1,stroke=0)
box(0,662,W,180,navy)
text(40,795,'DATACO DISPATCH RELIABILITY  /  ENGINEERING CASE',10,True,'#86DBCC')
text(40,746,'When orders miss the',29,True,'#FFFFFF')
text(40,708,'dispatch plan',29,True,'#FFFFFF')
text(40,680,'DataCo v5  |  January 2015 to January 2018  |  Order date',11,False,'#D6E6EB')
for i,(value,label) in enumerate([(f'{pct:.2f}%','Dispatched late'),(f'{N:,}','Eligible orders'),(f'{mean:.2f} days','Mean delay among late orders')]):
    x=40+i*175
    box(x,585,161,58,'#EAF5F2');text(x+12,612,value,21,True,teal);text(x+12,595,label,9,False,gray)
text(40,553,'Dispatch performance by shipping mode',15,True)
text(40,532,'Orders counted once. Late means actual dispatch days exceeded planned days.',9,False,gray)
for x,t in ((40,'Mode'),(322,'Eligible'),(388,'Late'),(460,'Late share'),(552,'Mean delay')):
    text(x,505,t,9,True,right=x!=40)
for i,r in enumerate(sorted(m['by_mode'],key=lambda x:-x[1])):
    mode,n,l,d,p,avg=r
    y=477-27*i
    box(40,y-8,514,22,'#F1F6F7' if i%2==0 else '#FFFFFF')
    text(45,y,mode,10,True)
    for x,t in ((322,f'{n:,}'),(388,f'{l:,}'),(460,f'{p:.2f}%'),(552,f'{avg:.2f} d')):
        text(x,y,t,10,right=True)
text(40,371,'Where to investigate',15,True)
text(40,348,'Standard Class has the most late orders (14,995). Second Class has the',10)
text(40,331,'largest average delay among late orders (2.50 days). Check the planned-day',10)
text(40,314,'definition before interpreting First Class: all recorded eligible orders are late.',10)
text(40,279,'Engineering proof',15,True)
text(40,255,'Verified CSV  →  Python validation  →  SQLite order model  →  SQL report',11,True,teal)
text(40,235,f'{m["line_count"]:,} lines become {m["all_orders"]:,} orders. Excluded 2,855 canceled/fraud orders.',10)
text(40,218,'Two loads into the same on-disk database gave identical rows and KPIs.',10)
text(40,201,'An independent calculation on the CSV matched the SQL counts and totals.',10)
text(40,165,'SCOPE AND LIMITS',9,True,teal)
text(40,147,'The source records order-to-dispatch time, not delivery to the customer.',9,False,gray)
text(40,132,'Order mix and line coverage change in late 2017, so we do not infer a trend.',9,False,gray)
text(40,117,'The data shows where delays appear, not what caused them.',9,False,gray)
text(40,66,'SOURCE  Constante, Silva & Pereira (2019), DataCo v5. CC BY 4.0; derived analysis.',9,False,gray)
text(40,49,'doi.org/10.17632/8gx2fvg2k6.5',9,True,teal)
c.linkURL('https://doi.org/10.17632/8gx2fvg2k6.5',(40,46,235,60))
c.showPage();c.save()
