import {initializeApp} from "firebase/app";
import {initializeFirestore,persistentLocalCache,persistentMultipleTabManager,connectFirestoreEmulator,collection,doc,setDoc,deleteDoc,onSnapshot,getDocsFromServer} from "firebase/firestore";
const conf=self.FIREBASE, app=initializeApp(conf);
const db=initializeFirestore(app,{localCache:persistentLocalCache({tabManager:persistentMultipleTabManager()})});
if(conf.emulator)connectFirestoreEmulator(db,"127.0.0.1",conf.emulator);
const col=(code,n)=>collection(db,"families",code,n);
const failed=()=>dispatchEvent(new Event("sync-error"));
// Stejné rozhraní, jaké stránka používá v Claude. Zápis se hned uloží v telefonu a odešle se, až bude internet.
export const open=code=>({collection:n=>({
  onSnapshot(ok,bad){
    let got=false;
    const t=setTimeout(()=>{if(!got)ok({metadata:{fromCache:false},docs:[]})},3000);
    return onSnapshot(col(code,n),s=>{got=true;clearTimeout(t);ok({metadata:{fromCache:false},docs:s.docs})},e=>{clearTimeout(t);bad?.(e);failed()});
  },
  doc:id=>({
    async set(v){setDoc(doc(col(code,n),id),v).catch(failed)},
    async delete(){deleteDoc(doc(col(code,n),id)).catch(failed)}
  })
})});
const limit=(p,ms)=>Promise.race([p,new Promise((_,x)=>setTimeout(()=>x(new Error("timeout")),ms))]);
// Ověří spojení a nahraje dosavadní seznam do nové rodiny
export async function create(code,data){
  await limit(getDocsFromServer(col(code,"items")),12000);
  await limit(Promise.all(Object.entries(data).flatMap(([n,list])=>list.map(([id,v])=>setDoc(doc(col(code,n),id),v)))),15000);
}
export const check=code=>limit(getDocsFromServer(col(code,"items")),12000);
