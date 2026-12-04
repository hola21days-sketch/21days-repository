// Ejemplo (lo reescribe el agente en cada ejecución)
const CREDS=(c,s)=>`Cliente: ${c}\nQué hicimos: ${s}\n\n¿Quieres que tu negocio se vea así? Escríbenos.`;
window.POSTS=[
{id:'a1', slides:[
  {t:'cover', bg:'lime', text:'74.424 personas.', labs:[['Cliente','La Tremenda'],['Vídeo','Las cuentas de un restaurante'],['Fecha','20/11/2026']]},
  {t:'num', bg:'cream', tag:'Visualizaciones', to:74424, unit:'en Instagram', note:'Reel del 20 de noviembre · orgánico, sin anuncios'},
  {t:'point', bg:'white', n:'01', tag:'La idea', light:'Hablar de dinero ', bold:'sin miedo.', p:'148 hamburguesas para pagar un sueldo. Un dato real del negocio que todo el mundo quiere saber.'},
  {t:'photo', img:'A/web/casos/la-tremenda/04_personas.jpg', labs:{tl:['Cliente','La Tremenda'], br:['Ciudad','Barberà · Granollers']}},
  {t:'cta'}
]}
];
