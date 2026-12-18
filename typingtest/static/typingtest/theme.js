(function(){
var TH=[
 ["focus","#1F2A27","#26332F","#E6EFEA","#7E948B","#8FB9A8",1],
 ["comfort","#2B2420","#342C27","#F0E6DC","#9C8B7C","#D4A373",1],
 ["forest","#1A2A20","#213328","#E3F1E6","#78957F","#7FC48F",1],
 ["lavender","#231F33","#2B2640","#EAE6F7","#8C84AD","#B79CF0",1],
 ["paper","#F4F1EA","#FFFFFF","#2B2B2B","#8A857B","#2F7D6B",0],
 ["oled","#000000","#0C0C0C","#EDEDED","#7A7A7A","#6EA8FF",1],
 ["contrast","#000000","#111111","#FFFFFF","#BDBDBD","#FFD400",1],
 ["midnight","#0F1426","#161D36","#E4E9FA","#7B87B0","#5B8CFF",1],
 ["carbon","#1B1B1D","#242427","#EDEDED","#8A8A90","#FF9F43",1],
 ["graphite","#2A2F36","#323843","#E8EBF0","#8D96A4","#9AA8BD",1],
 ["ocean","#0B2530","#103341","#DDF2F7","#6FA0AE","#3CC4DD",1],
 ["sunset","#2A1C1C","#352323","#FBE9E2","#A8827A","#FF8A65",1],
 ["aurora","#0D211F","#132C29","#DFF7F2","#72A59C","#2EE6C0",1],
 ["rose","#2A1822","#35202C","#FBE6EF","#A77A8D","#FF6FA5",1],
 ["mono","#121212","#1C1C1C","#F2F2F2","#808080","#E0E0E0",1],
 ["ivory","#FBF6EA","#FFFFFF","#3A2F1F","#8F8268","#B07A2A",0],
 ["snow","#F3F7FB","#FFFFFF","#14213D","#6A7A93","#2F6FDE",0]
];
var VIBES={
 neon:["#7C3AED","#EC4899"],
 sunset:["#FF7A18","#FF3D77"],
 mint:["#14B8A6","#3B82F6"],
 ocean:["#0EA5E9","#6366F1"],
 lava:["#EF4444","#F59E0B"],
 lime:["#84CC16","#10B981"],
 candy:["#F472B6","#A78BFA"]
};
var DEF={theme:"snow",accent:null,vibe:"ocean",size:22,stop:false,vk:false,caret:"line"};
function load(){
  var p={};try{p=JSON.parse(localStorage.getItem("tf-prefs")||"{}")}catch(e){}
  var o={};for(var k in DEF)o[k]=(k in p)?p[k]:DEF[k];
  if(!VIBES[o.vibe])o.vibe="ocean";
  return o;
}
function save(p){try{localStorage.setItem("tf-prefs",JSON.stringify(p))}catch(e){}}
function ink(h){
  var n=parseInt(h.slice(1),16),r=n>>16,g=(n>>8)&255,b=n&255;
  return (0.299*r+0.587*g+0.114*b)>150?"#101418":"#FFFFFF";
}
function apply(p){
  var st=document.documentElement.style;
  ["--bg","--surface","--ink","--muted","--line","--accent","--accent-ink","--bad","--caret","--g1","--g2","--on","color-scheme"]
    .forEach(function(v){st.removeProperty(v)});
  var t=null;TH.forEach(function(x){if(x[0]===p.theme)t=x});
  if(t){
    st.setProperty("--bg",t[1]);st.setProperty("--surface",t[2]);
    st.setProperty("--ink",t[3]);st.setProperty("--muted",t[4]);
    st.setProperty("--line","color-mix(in srgb,"+t[4]+" 35%,"+t[1]+")");
    st.setProperty("--accent",t[5]);st.setProperty("--accent-ink",ink(t[5]));
    st.setProperty("--bad",t[6]?"#FF6B81":"#D6314B");
    st.setProperty("--caret","var(--accent)");
    st.setProperty("color-scheme",t[6]?"dark":"light");
  }
  var g=VIBES[p.vibe]||VIBES.ocean;
  st.setProperty("--g1",g[0]);st.setProperty("--g2",g[1]);
  if(p.accent){
    st.setProperty("--accent",p.accent);st.setProperty("--accent-ink",ink(p.accent));
    st.setProperty("--g1",p.accent);st.setProperty("--g2",p.accent);st.setProperty("--on",ink(p.accent));
  }
}
window.TF={themes:TH,vibes:VIBES,load:load,save:save,apply:apply};
apply(load());
})();