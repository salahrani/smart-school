'use client'
import {useEffect,useState} from 'react'
import {api} from '../lib/api'
export function useData(path,init){const [d,set]=useState(init);const load=()=>api(path).then(set).catch(()=>{});useEffect(()=>{load()},[]);return [d,load]}
export function Library({upload}){
 const [list,load]=useData('/materials',[])
 async function send(e){e.preventDefault();const f=e.target;await api('/materials',new FormData(f));f.reset();load()}
 const open=async id=>{const b=await api(`/materials/${id}/file`);const a=document.createElement('a');a.href=URL.createObjectURL(b);a.download=`material-${id}.pdf`;a.click()}
 return <section className="card"><h2 className="font-bold">مكتبة المذكرات</h2>
  {upload&&<form onSubmit={send} className="space-y-2"><input name="title" className="in" placeholder="عنوان المذكرة" required/><input name="file" type="file" accept=".pdf" required/><button className="btn">رفع PDF</button></form>}
  {list.length?list.map(m=><button key={m.id} onClick={()=>open(m.id)} className="block">{m.subject}: <u>{m.title}</u></button>):<p>لا توجد مذكرات بعد.</p>}</section>
}
