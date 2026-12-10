import {json,settings,CP} from './_lib.mjs';
// Public switches for the popup, top bar and ranking. Set by the owner in the admin page (Offers tab).
export default async()=>{const S=await settings();return json({popup:S.popup!==false,popup_delay:S.popup_delay,popup_pages:S.popup_pages,popup_hours:S.popup_hours,popup_kicker:S.popup_kicker,banner:S.banner!==false&&!!CP.enabled,ranking:!!S.ranking,founders:!!S.founders});};
