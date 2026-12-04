// Exact expected public bytes for live smoke tests. Execute the same wrapper in
// real workerd, rather than stripping injected markup and weakening the hash.
import {createRequire} from 'node:module';
import {fileURLToPath} from 'node:url';
const require=createRequire((process.env.FREE_ACCOUNT_RUNTIME_MODULES||'/tmp/fleet-header-runtime/node_modules')+'/package.json');
const {build}=require('esbuild'),{Miniflare}=require('miniflare');
let runtime;
async function start(){
 // Workers that mark the GA4 loader (Analytics Shield) announce it in a response
 // header; replay the same mark from that header instead of loosening the hash.
 const bundle=await build({stdin:{contents:`import {withFleetAccount} from './edge.mjs';import {shieldHtml,SHIELD_HEADER} from '../fleet-analytics/shield.mjs';const wrapped=withFleetAccount({fetch(req,env){const page=new Response(env.html,{headers:env.headers});return shieldHtml(req,page,page.headers.get(SHIELD_HEADER)||'')}});export default {async fetch(req){const data=await req.json();return wrapped.fetch(new Request(data.url),data)}}`,resolveDir:fileURLToPath(new URL('.',import.meta.url))},bundle:true,format:'esm',platform:'neutral',write:false});
 return new Miniflare({modules:true,script:bundle.outputFiles[0].text,compatibilityDate:'2026-08-01'});
}
export async function expectedHTML(bytes,url,headers){
 runtime??=start();const mf=await runtime;
 const response=await mf.dispatchFetch('http://fixture.local/',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({html:bytes.toString(),url,headers:Object.fromEntries(headers)})});
 return Buffer.from(await response.arrayBuffer());
}
export async function closeExpectedHTML(){if(runtime)await(await runtime).dispose();}
