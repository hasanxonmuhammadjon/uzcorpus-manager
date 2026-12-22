export async function api(path:string,options:RequestInit={}){
 let r:Response;
 try {r=await fetch('/api'+path,{...options,headers:options.body instanceof FormData?options.headers:{'Content-Type':'application/json',...options.headers}})} catch {throw Error('Serverga ulanib bo‘lmadi. Backend ishga tushganini tekshiring.')}
 if(!r.ok){const d=await r.json().catch(()=>({}));throw Error(typeof d.detail==='string'?d.detail:'Ma’lumotlarni tekshiring. So‘rov bajarilmadi.')}
 return r.status===204?null:r.json();
}
export function query(values:Record<string,unknown>){return new URLSearchParams(Object.entries(values).filter(([,v])=>v!==''&&v!=null).map(([k,v])=>[k,String(v)])).toString()}
