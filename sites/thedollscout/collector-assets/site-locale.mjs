// Stable home identities. Root '/' is canonical English (US); deep English URLs stay unprefixed.
export const HOME_PATHS=Object.freeze({en:'/',de:'/de/',zh:'/zh/'});
export const DEFAULT_LANGUAGE='en';
export function pageLanguage(path){
 if(path==='/'||path==='/index.html')return DEFAULT_LANGUAGE;
 const match=/^\/(en|de|zh|th|nl)(?:\/|$)/.exec(path||'');
 return match?match[1]:'en';
}
