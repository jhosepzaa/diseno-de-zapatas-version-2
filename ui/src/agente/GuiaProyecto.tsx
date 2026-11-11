import { useEffect, useRef } from 'react';
import { faltantesProyecto, type BorradorPlanta } from '../lib/proyectoPlanta';
import type { GrupoPlanta } from '../lib/api';
import type { Pestana } from '../components/Cima';

/** Orienta la navegación; presencia de datos nunca equivale a verificación resistente. */
export default function GuiaProyecto({borrador,actual,onIr}:{borrador:BorradorPlanta;actual:Pestana;onIr:(p:Pestana)=>void}) {
  const menu=useRef<HTMLDetailsElement>(null);
  const faltan=faltantesProyecto(borrador);
  const grupos=(Array.isArray(borrador.resto.grupos)?borrador.resto.grupos:[]) as GrupoPlanta[];
  const aprobados=grupos.filter(g=>g.aprobacion.estado==='aprobado').length;
  const siguiente:Pestana=faltan.length?'terreno':!borrador.elementos.length?'columnas':'cimentacion';
  const pasos:[Pestana,string,string][]=[
    ['terreno','Define el terreno',faltan.length?`Por completar: ${faltan.join(', ')}`:'Datos mínimos declarados; revisa el lindero y el suelo.'],
    ['columnas','Revisa elementos y cargas',borrador.elementos.length?`${borrador.elementos.length} elementos en el proyecto. Revisa sus cargas y procedencia.`:'Importa tus archivos o incorpora los elementos manualmente.'],
    ['cimentacion','Diseña las cimentaciones',`${grupos.length} grupos · ${aprobados} aprobados para calcular. Agrupar o aprobar no demuestra conformidad.`],
    ['agente','Consulta al agente','Opcional. Propone alternativas y explica las trazas; tú decides.'],
  ];
  useEffect(()=>{
    const fuera=(e:PointerEvent)=>{if(menu.current&&!menu.current.contains(e.target as Node))menu.current.open=false;};
    document.addEventListener('pointerdown',fuera);return()=>document.removeEventListener('pointerdown',fuera);
  },[]);
  function ir(p:Pestana){if(menu.current)menu.current.open=false;onIr(p);}
  return <details className="guia-proyecto" ref={menu} onKeyDown={e=>{if(e.key==='Escape'){e.preventDefault();if(menu.current){menu.current.open=false;menu.current.querySelector('summary')?.focus();}}}}>
    <summary aria-label="Guía del proyecto"><span aria-hidden="true">◈</span> Guía</summary>
    <section className="guia-contenido" aria-label="Guía del proyecto">
      <header><span className="ux-eyebrow">Tu siguiente paso</span><h2>Del terreno a una decisión trazable</h2><p>Avanza a tu ritmo. El diseño manual funciona sin el agente.</p></header>
      <ol>{pasos.map(([id,titulo,detalle],i)=><li key={id}><button type="button" aria-current={actual===id?'step':undefined} onClick={()=>ir(id)}><span className="guia-numero" aria-hidden="true">{i+1}</span><span><strong>{titulo}</strong><small>{detalle}</small></span><span aria-hidden="true">↗</span></button></li>)}</ol>
      <button className="guia-continuar" onClick={()=>ir(siguiente)}>Continuar en {siguiente==='terreno'?'Terreno':siguiente==='columnas'?'Columnas y Placas':'Cimentaciones'} <span aria-hidden="true">→</span></button>
      <p className="guia-nota">Esta guía muestra datos y agrupaciones. El estado de ingeniería lo entrega el motor al calcular.</p>
    </section>
  </details>;
}
