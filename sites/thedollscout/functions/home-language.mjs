// Explicit stable homepage canonicalization; zero IP, Accept-Language or cookie auto-redirects.
export function homeLanguageRedirect(request){
 if(!['GET','HEAD'].includes(request.method))return null;
 const url=new URL(request.url);
 const targets={
  '/index.html':'/',
  '/en':'/',
  '/en/':'/',
  '/en/index.html':'/',
  '/de':'/de/',
  '/de/index.html':'/de/',
  '/zh':'/zh/',
  '/zh/index.html':'/zh/',
 };
 if(!Object.hasOwn(targets,url.pathname))return null;
 url.pathname=targets[url.pathname];
 return new Response(null,{status:308,headers:{location:url.href,'cache-control':'public, max-age=300'}});
}
