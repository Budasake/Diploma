"""python3 export_md.py DOC.md tech|uml NAME[,NAME…] OUT.html — page that renders those Mermaid blocks."""
import json, re, sys
md, theme, names, out = sys.argv[1], sys.argv[2], sys.argv[3].split(","), sys.argv[4]
pairs = dict(re.findall(r"<!-- file: (\S+) -->\n```mermaid\n(.*?)```", open(md, encoding="utf-8").read(), re.S))
blocks = [pairs[n] for n in names]
init = ("{startOnLoad:false, theme:'default', fontFamily:'Arial, sans-serif', flowchart:{wrappingWidth:320}}" if theme == "tech" else
        "{startOnLoad:false, theme:'base', themeVariables:{primaryColor:'#BFE3F7',primaryBorderColor:'#1F5F8B',primaryTextColor:'#000',"
        "lineColor:'#333',secondaryColor:'#EAF3FC',tertiaryColor:'#F5FAFE',actorBkg:'#BFE3F7',actorBorder:'#1F5F8B',"
        "noteBkgColor:'#FFF4CC',activationBkgColor:'#BFE3F7'}, fontFamily:'Arial, sans-serif', flowchart:{wrappingWidth:320}}")
open(out, "w", encoding="utf-8").write(f"""<!doctype html><html><body style="background:#fff"><div id=out></div><script type=module>
import mermaid from 'https://cdn.jsdelivr.net/npm/mermaid@11.4.1/dist/mermaid.esm.min.mjs';
mermaid.initialize({init});
const blocks={json.dumps(blocks)}, names={json.dumps(names)}; window.results=[];
async function save(name, body){{ await fetch('/save?name='+name,{{method:'POST',body}}); }}
for (let i=0;i<blocks.length;i++){{
  try{{
    let {{svg}}=await mermaid.render('d'+i,blocks[i]);
    const wrap=document.createElement('div'); wrap.innerHTML=svg; document.getElementById('out').appendChild(wrap);
    const el=wrap.querySelector('svg'); const vb=el.viewBox.baseVal; const w=Math.ceil(vb.width), h=Math.ceil(vb.height);
    el.setAttribute('width',w); el.setAttribute('height',h); el.style.maxWidth='none'; el.style.backgroundColor='#ffffff';
    const xml=new XMLSerializer().serializeToString(el);
    await save(names[i]+'.svg', xml);
    const img=new Image(); img.src='data:image/svg+xml;charset=utf-8,'+encodeURIComponent(xml); await img.decode();
    const c=document.createElement('canvas'); c.width=w*3; c.height=h*3;
    const ctx=c.getContext('2d'); ctx.fillStyle='#fff'; ctx.fillRect(0,0,c.width,c.height); ctx.drawImage(img,0,0,c.width,c.height);
    await save(names[i]+'.png', c.toDataURL('image/png'));
    results.push(names[i]+' ok '+w+'x'+h);
  }}catch(e){{ results.push(names[i]+' ERR '+String(e.message||e).slice(0,200)); }}
}}
window.done=true;
</script></body></html>""")
print(len(blocks), "blocks")
