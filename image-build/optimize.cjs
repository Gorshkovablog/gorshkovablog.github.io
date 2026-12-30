const fs = require('node:fs');
const path = require('node:path');
const sharp = require('sharp');
const root = path.resolve(process.argv[2]);
const pages = process.argv.slice(3);
const files = new Map();
const pattern = /<img\b[^>]*?\ssrc="([^"]+)"[^>]*>/gi;
function source(page, src) {
  const base = new URL('/' + path.relative(root,page), 'https://local.invalid/');
  const u = new URL(src,base);
  if(u.origin !== base.origin || !/\.(webp|png|jpe?g)$/i.test(u.pathname)) return;
  return u.pathname;
}
function config(key, page, tag) {
  if(key.endsWith('/new-note.png')) return [[96,192,288], '90px'];
  if(key.endsWith('/anastasia-listova-portrait.png')) return [[256,480,720], '(max-width:1000px) 175px, 240px'];
  if(page === 'index.html' || page === 'recipes/index.html')
    return [[360,640,960], '(max-width:1000px) 47vw, (max-width:1360px) 24vw, 320px'];
  if(page === 'about/index.html') return [[360,640,960], '(max-width:720px) 90vw, 440px'];
  if(tag.includes('loading="lazy"')) return [[360,640,960], '(max-width:380px) 90vw, 350px'];
  return [[480,800,1200], '(max-width:760px) 90vw, 520px'];
}
const html = pages.map(page => [page, fs.readFileSync(page, 'utf8')]);
for(const [page,text] of html) {
  for(const [tag,src] of text.matchAll(pattern)) {
    const key = source(page,src);
    if(!key || tag.includes('srcset=')) continue;
    if(!files.has(key)) files.set(key,{widths:new Set(),urls:new Map()});
    const item = files.get(key);
    for(const w of config(key,path.relative(root,page),tag)[0]) item.widths.add(w);
  }
}
async function resize([key,item]) {
  const input = path.join(root,key);
  const meta = await sharp(input).metadata();
  if(meta.pages > 1) return;
  const max = meta.orientation >= 5 ? meta.height : meta.width;
  for(const size of item.widths) {
    const w = Math.min(max,size);
    const url = '/optimized' + key + '.' + w + '.webp';
    const out = path.join(root,url);
    if(!fs.existsSync(out)) {
      fs.mkdirSync(path.dirname(out),{recursive:true});
      await sharp(input).rotate().resize({width:w,withoutEnlargement:true})
        .webp({quality:key.endsWith('.png')?90:84,effort:4}).toFile(out);
    }
    item.urls.set(size,[w,url]);
  }
}
async function build(){
  const queue = [...files];
  await Promise.all([1,2,3].map(async()=>{while(queue.length) await resize(queue.pop())}));
  for(const [page,text] of html){
    const output=text.replace(pattern,(tag,src)=>{
      const key=source(page,src);
      const item=files.get(key);
      if(!item?.urls.size || tag.includes('srcset=')) return tag;
      const [widths,sizes]=config(key,path.relative(root,page),tag);
      const variants=new Map(widths.map(w=>item.urls.get(w)));
      const set=[...variants].map(([w,url])=>url+' '+w+'w').join(', ');
      return tag.replace('src="'+src+'"','src="'+item.urls.get(widths[1])[1]+'" srcset="'+set+'" sizes="'+sizes+'"');
    });
    fs.writeFileSync(page,output);
  }
  console.log('Responsive images:',files.size);
}
build().catch(e=>{console.error(e);process.exitCode=1});
