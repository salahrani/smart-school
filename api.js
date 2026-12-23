const URL_=process.env.NEXT_PUBLIC_API_URL||'http://localhost:8000'
export async function api(path,body,method){
 const form=body instanceof FormData
 const r=await fetch(URL_+path,{method:method||(body?'POST':'GET'),body:form?body:body&&JSON.stringify(body),
  headers:{Authorization:'Bearer '+(sessionStorage.token||''),...(body&&!form&&{'Content-Type':'application/json'})}})
 if(!r.ok){const e=await r.json().catch(()=>({}));alert(e.detail||'حدث خطأ');throw new Error()}
 return r.headers.get('content-type')?.includes('pdf')?r.blob():r.json()
}
export const values=e=>{e.preventDefault();return Object.fromEntries(new FormData(e.target))}
