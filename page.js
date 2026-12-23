'use client'
import {useEffect,useState} from 'react'
import {api,values} from '../lib/api'
import {Admin,Teacher} from '../components/Staff'
import Student from '../components/Student'
export default function Page(){
 const [u,setU]=useState(null)
 useEffect(()=>{if(sessionStorage.user)setU(JSON.parse(sessionStorage.user))},[])
 async function login(e){const r=await api('/login',values(e));sessionStorage.token=r.token;sessionStorage.user=JSON.stringify(r);setU(r)}
 if(!u)return <form onSubmit={login} className="card max-w-sm mx-auto mt-16">
  <h1 className="text-2xl font-bold text-gold">منصة المدرسة الذكية</h1>
  <input name="username" className="in" placeholder="اسم المستخدم" required/>
  <input name="password" type="password" className="in" placeholder="كلمة المرور" required/>
  <button className="btn w-full">دخول</button></form>
 const View={admin:Admin,teacher:Teacher,student:Student}[u.role]
 return <div className="space-y-4"><header className="flex justify-between items-center"><b className="text-gold">{u.name}</b>
  <button onClick={()=>{sessionStorage.clear();setU(null)}}>خروج</button></header><View/></div>
}
