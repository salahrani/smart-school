'use client'
import {useState} from 'react'
import {api,values} from '../lib/api'
import {Library,useData} from './Library'
export default function Student(){
 const [subs]=useData('/subjects',[]),[mine,load]=useData('/my-answers',[])
 const [sid,setSid]=useState(''),[chat,setChat]=useState([]),[quiz,setQuiz]=useState(null),[ans,setAns]=useState([]),[res,setRes]=useState(null),[busy,setBusy]=useState(false)
 const run=async f=>{setBusy(true);try{await f()}catch{}setBusy(false)}
 const ask=e=>{const f=e.target,v=values(e);run(async()=>{const r=await api('/chat',{...v,subject_id:+sid});setChat(c=>[...c,[v.question,r.answer]]);f.reset();load()})}
 const make=e=>{const v=values(e);run(async()=>{setQuiz(await api('/quiz',{...v,subject_id:+sid}));setAns([]);setRes(null)})}
 return <><select className="in" value={sid} onChange={e=>{setSid(e.target.value);setQuiz(null)}}><option value="">اختر المادة</option>{subs.map(s=><option key={s.id} value={s.id}>{s.name}</option>)}</select>
  <section className="card"><h2 className="font-bold text-gold">المساعد الدراسي</h2><p className="text-sm opacity-70">محادثاتك يطّلع عليها معلم المادة.</p>
   {chat.map(([q,a],i)=><div key={i}><b>{q}</b><p className="whitespace-pre-wrap">{a}</p></div>)}
   <form onSubmit={ask} className="flex gap-2"><input name="question" className="in" placeholder="اكتب سؤالك" required/><button className="btn" disabled={busy||!sid}>اسأل</button></form></section>
  <section className="card"><h2 className="font-bold">كويز ذاتي</h2>
   <form onSubmit={make} className="flex gap-2"><input name="count" type="number" min="1" max="20" defaultValue="5" className="in"/><select name="difficulty" className="in"><option>سهل</option><option>متوسط</option><option>صعب</option></select><button className="btn" disabled={busy||!sid}>إنشاء</button></form>
   {quiz?.questions.map((q,i)=><fieldset key={quiz.id+'-'+i}><legend>{i+1}. {q.q}</legend>{q.options.map((o,j)=><label key={j} className="block"><input type="radio" name={'q'+i} onChange={()=>setAns(a=>{const n=[...a];n[i]=j;return n})}/> {o}</label>)}</fieldset>)}
   {quiz&&(res?<b className="text-gold">نتيجتك: {res.score} من {res.total}</b>:<button className="btn" onClick={()=>run(async()=>setRes(await api('/quiz/'+quiz.id,{answers:Array.from(ans,x=>x??-1)})))}>تصحيح وحفظ</button>)}</section>
  {mine.length>0&&<section className="card"><h2 className="font-bold">أسئلتي المرسلة للمعلم</h2>{mine.map((m,i)=><p key={i}>{m.question}: {m.answer||'بانتظار الرد'}</p>)}</section>}
  <Library/></>
}
