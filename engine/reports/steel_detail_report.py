"""Memoria gráfica de propuestas, sin cambiar geometría ni verificaciones."""
from html import escape

def render_scene(scene):
    def f(x):return '—' if x is None else f'{x:.5g}'
    rows=''.join('<tr>'+''.join('<td>'+escape(str(v))+'</td>' for v in [g.label,g.source_status,f(g.count),f(g.diameter_m),f(g.nominal_spacing_m),f(g.physical_spacing_m),f(g.bar_length_m),'; '.join(g.notes)])+'</tr>' for g in scene.groups)
    drawings=[]
    colors=['#b54827','#167a68','#2a5f9c','#865799','#866227','#8d3c63']
    for name,axes in [('Planta XY',(0,1)),('Alzado XZ',(0,2)),('Corte YZ',(1,2))]:
        points=[q for p in scene.paths for q in p.points]+[(s.box.center.x+sign*s.box.size.x/2,s.box.center.y+sign*s.box.size.y/2,s.box.center.z+sign*s.box.size.z/2) for s in scene.solids for sign in (-1,1)]
        if not points:continue
        lo=[min(p[a] for p in points) for a in axes];hi=[max(p[a] for p in points) for a in axes]
        margin=max(hi[0]-lo[0],hi[1]-lo[1],.1)*.08
        shapes=[]
        for solid in scene.solids:
            b=solid.box;c=[b.center.x,b.center.y,b.center.z];d=[b.size.x,b.size.y,b.size.z];i,j=axes
            shapes.append(f'<rect x="{c[i]-d[i]/2}" y="{-c[j]-d[j]/2}" width="{d[i]}" height="{d[j]}" fill="#e8e6e0" fill-opacity=".3" stroke="#8896a2" stroke-width="1" vector-effect="non-scaling-stroke"/>')
        for path in scene.paths:
            color=colors[next(i for i,g in enumerate(scene.groups) if g.id==path.group)%len(colors)]
            pts=' '.join(f'{q[axes[0]]},{-q[axes[1]]}' for q in path.points)
            shapes.append(f'<polyline points="{pts}" fill="none" stroke="{color}" stroke-width="1.5" vector-effect="non-scaling-stroke"><title>'+escape(path.id)+'</title></polyline>')
            if all(abs(q[axes[0]]-path.points[0][axes[0]])<1e-12 and abs(q[axes[1]]-path.points[0][axes[1]])<1e-12 for q in path.points):
                shapes.append(f'<circle cx="{path.points[0][axes[0]]}" cy="{-path.points[0][axes[1]]}" r="{path.diameter_m/2}" fill="{color}"><title>'+escape(path.id)+'</title></circle>')
        drawings.append(f'<section><h2>{name}</h2><svg xmlns="http://www.w3.org/2000/svg" viewBox="{lo[0]-margin} {-hi[1]-margin} {hi[0]-lo[0]+2*margin} {hi[1]-lo[1]+2*margin}">'+''.join(shapes)+'</svg></section>')
    return '<!doctype html><html lang="es"><meta charset="utf-8"><title>Propuesta de acero</title><style>body{font:13px system-ui;margin:20px}table{width:100%;table-layout:fixed;border-collapse:collapse;font-size:10px}td,th{padding:5px;border:1px solid #ccc;box-sizing:border-box;overflow-wrap:normal;word-break:normal}th:nth-child(1){width:18%}th:nth-child(2){width:12%}th:nth-child(3){width:5%}th:nth-child(4){width:7%}th:nth-child(5),th:nth-child(6){width:9%}th:nth-child(7){width:10%}th:nth-child(8){width:30%}td:not(:first-child):not(:last-child){white-space:nowrap}td:first-child,h1,p{overflow-wrap:anywhere}svg{width:100%;height:145mm}section{break-inside:avoid}@page{size:A4 landscape;margin:12mm}thead{display:table-header-group}tr{break-inside:avoid}</style><h1>Propuesta de acero · '+escape(scene.alternative_id)+'</h1><p>'+escape(scene.scope)+' · Estado de origen: '+escape(scene.source_status)+'</p>'+''.join('<p>'+escape(n)+'</p>' for n in scene.notes)+'<table><thead><tr>'+''.join('<th>'+t+'</th>' for t in ['Grupo','Estado origen','n','Ø m','s nominal m','s física m','Longitud recta/eje m','Límites'])+'</tr></thead><tbody>'+rows+'</tbody></table>'+''.join(drawings)+'<h2>Identidad de cálculo</h2><p>'+escape(scene.source_key)+'</p></html>'

