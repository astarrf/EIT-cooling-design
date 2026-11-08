"""Render engineering-layout alternatives at the same scale; archive scheme A."""
import os
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
os.environ.setdefault('QT_QPA_FONTDIR','C:/Windows/Fonts')
import hashlib
import json
import shutil
from pathlib import Path
from PySide6.QtCore import QRectF,QSize,Qt
from PySide6.QtGui import QImage,QPainter,QFont,QColor
from PySide6.QtWidgets import QApplication
from PySide6.QtSvg import QSvgRenderer,QSvgGenerator

HERE=Path(__file__).resolve().parent
PREV=HERE.parent/'397nm_36x24_fiber_v3'
app=QApplication.instance() or QApplication([])
snap=HERE/'saved_scheme_A_v3';snap.mkdir(exist_ok=True)
manifest={}
for name in ['397nm_36x24_5DP_6FC_v3.json','397nm_compact_review.png','397nm_compact_review.svg','verification.json']:
    source=PREV/name;dest=snap/name
    if dest.exists():assert dest.read_bytes()==source.read_bytes(),'Existing saved A differs; do not overwrite'
    else:shutil.copy2(source,dest)
    manifest[name]={'sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'source':str(source)}
(snap/'snapshot_manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')

left=QSvgRenderer(str(PREV/'397nm_compact_review.svg'))
right=QSvgRenderer(str(HERE/'397nm_long_edge_review.svg'))
assert left.isValid() and right.isValid()
w,h=1910,815
def paint(p):
    p.setRenderHints(QPainter.Antialiasing|QPainter.TextAntialiasing)
    p.fillRect(QRectF(0,0,w,h),QColor('white'))
    def txt(x,y,width,text,size=17,bold=False,color='#0f172a'):
        f=QFont('Microsoft YaHei');f.setPixelSize(size);f.setBold(bold);p.setFont(f);p.setPen(QColor(color))
        p.drawText(QRectF(x,y,width,60),Qt.AlignLeft|Qt.AlignTop,text)
    txt(20,10,930,'A  已保存的横向分层布局 / v3',24,True)
    txt(970,10,920,'B  沿 36 英寸长边并排 / v4',24,True)
    txt(20,45,930,'原文件保留 300 mm 激光头预留；确认 240 mm 后此框可缩短。',15)
    txt(970,45,920,'采用 240 mm DL pro；图上方长边为主要操作侧。',15)
    left.render(p,QRectF(10,80,934,643.5))
    right.render(p,QRectF(960,80,934,643.5))
    txt(20,735,1840,'两版板面均为 36 × 24 in，图面比例相同；5 套双程、6 个入纤端、频率与关键透镜光程保持一致。',17,True)
    txt(20,775,1840,'B：回射镜距同一长边 30 mm，AOM 距该边约 226 mm；均为已做二维间隙检查的初稿，实物底座与接口仍需核对。',16)
img=QImage(w*2,h*2,QImage.Format_ARGB32);img.fill(Qt.white)
p=QPainter(img);p.scale(2,2);paint(p);p.end();img.save(str(HERE/'397nm_layout_A_vs_B.png'))
gen=QSvgGenerator();gen.setFileName(str(HERE/'397nm_layout_A_vs_B.svg'))
gen.setSize(QSize(w,h));gen.setViewBox(QRectF(0,0,w,h));gen.setTitle('397 nm layout alternatives A and B')
p=QPainter(gen);paint(p);p.end()
print('Saved source snapshot, comparison PNG and SVG')
