'use client'
import {api,values} from '../lib/api'
import {Library,useData} from './Library'
export function Admin(){
 const [s,ls]=useData('/stats',{top:[]}),[subs,lsub]=useData('/subjects',[]),[users,lu]=useData('/users',[])
 const add=(path,after)=>async e=>{const f=e.target;await api(path,values(e));f.reset();after();ls()}
 return <><section className="card"><h2>الطلاب: {s.students} | الأسئلة (النشاط): {s.questions}</h2>
  <p>أكثر المواد سؤالاً: {s.top.map(t=>`${t.name} (${t.n})`).join('، ')||'لا يوجد'}</p></section>
  <form onSubmit={add('/subjects',lsub)} className="card"><input name="name" className="in" placeholder="مادة جديدة" required/><button className="btn">إضافة مادة</button></form>
  <form onSubmit={add('/users',lu)} className="card"><input name="name" className="in" placeholder="الاسم" required/><input name="username" className="in" placeholder="اسم المستخدم" required/><input name="password" type="password" minLength={8} className="in" placeholder="كلمة المرور" required/>
   <select name="role" className="in"><option value="student">طالب</option><option value="teacher">معلم</option></select>
   <select name="subject_id" className="in"><option value="">مادة المعلم</option>{subs.map(x=><option key={x.id} value={x.id}>{x.name}</option>)}</select><button className="btn">إضافة حساب</button></form>
  <section className="card">{users.filter(u=>u.role!=='admin').map(u=><div key={u.id} className="flex justify-between"><span>{u.name} ({u.role==='teacher'?'معلم':'طالب'})</span><button onClick={async()=>{if(confirm('حذف الحساب؟')){await api('/users/'+u.id,null,'DELETE');lu();ls()}}}>حذف</button></div>)}</section>
  <Library upload/></>
}
export function Teacher(){
 const [d,load]=useData('/teacher',{pending:[],logs:[],students:[]})
 return <><section className="card"><h2 className="font-bold text-gold">الأسئلة المعلقة ({d.pending.length})</h2>
  {d.pending.map(p=><form key={p.id} onSubmit={async e=>{await api('/pending/'+p.id,values(e));load()}} className="space-y-2"><p>{p.name}: {p.question}</p><textarea name="answer" className="in" required/><button className="btn">إرسال الإجابة</button></form>)}</section>
  <section className="card"><h2 className="font-bold">طلابي</h2>{d.students.map(s=><p key={s.name}>{s.name}: {s.questions} سؤال، متوسط الكويز {s.quiz??'-'}%</p>)}</section>
  <section className="card max-h-96 overflow-auto"><h2 className="font-bold">رقابة المحادثات</h2>{d.logs.map(l=><div key={l.id} className="border-b border-white/10 pb-2"><b>{l.name}: {l.question}</b><p className="whitespace-pre-wrap">{l.answer}</p></div>)}</section>
  <Library upload/></>
}
