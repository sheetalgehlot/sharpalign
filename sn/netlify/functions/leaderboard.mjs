import {json,board,settings} from './_lib.mjs';
// The ranking can be closed in the admin page (Offers tab). While closed, nobody sees ranks or prizes.
export default async()=>{if(!(await settings()).ranking)return json({closed:true,members:0,ranked:0,top:[]});const b=await board();return json({members:b.members,ranked:b.rows.length,top:b.rows.slice(0,20).map((x,i)=>({rank:i+1,n:x.n,name:x.mask}))});};
