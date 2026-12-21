#!/usr/bin/env node
// BPJ-only release freshness check. The shared guard remains exact for all other
// sites. A newer main can be accepted only when every changed path was audited
// as external content, or is one of the exact non-input records below.
// Do not add broad site, '*-assets', root-data, tools or workflow exceptions.
import {spawnSync} from 'node:child_process';
import {realpathSync} from 'node:fs';
import {pathToFileURL} from 'node:url';

const SHA=/^[0-9a-f]{40}$/;
const AUDITED_RECORDS=new Set([
  'sites/baipiaoji/docs/PRD-listing-pack-2026-10-31.md',
  'sites/baipiaoji/docs/coding-access-relays-2026-10-31.md',
  'data/marketing/tds-daily-plan.json',
  'data/autopilot/demand-digest.md',
  'data/fleet-evolution/latest.json',
  'data/fleet-evolution/latest.md',
  'data/fleet-evolution/pain-radar-check.json',
  'data/user-pain-radar.json',
  'docs/jarvis-radar-trial-2026-10-31.md',
  // AGI-only browser test: BPJ uses explicit test lists, never imports this
  // file and does not perform whole-repository test discovery.
  'sites/agiscorecard/tools/tianya/browser-test.mjs',
  // ECO-only release/test entrypoints: BPJ neither runs these workflows nor
  // imports these tests. Audited after the 2026-11-06 concurrent ECO release.
  // Keep exact paths: shared tools, runtime code and unknown workflows still
  // require a new BPJ build; do not exempt the whole ECO tools directory.
  '.github/workflows/check-eco-energy.yml',
  '.github/workflows/deploy-getecoback.yml',
  'sites/getecoback/tools/test_country_exports.mjs',
  'sites/getecoback/tools/test_energy_tariffs.mjs',
]);
const CONTENT_PREFIXES=[
  'sites/thedollscout/docs/',
  'sites/thedollscout/.agents/',
  'sites/getecoback/site/',
  'sites/getecoback/data/',
  'sites/getecoback/docs/',
  'sites/agiscorecard/docs/',
  'sites/agiscorecard/data/',
  'sites/agiscorecard/assets/',
];

export function allowedReleasePath(path){
  if(typeof path!=='string'||!path||/[\u0000-\u001f\u007f\\]/.test(path)||path.split('/').some(part=>!part||part==='.'||part==='..'))return false;
  if(AUDITED_RECORDS.has(path))return true;
  // All other shared/release infrastructure is protected, even under an
  // allowed content prefix. AGI tools include inputs used by BPJ account gates.
  if(path.split('/').some(part=>['tools','functions','.github'].includes(part)))return false;
  if(path==='sites/thedollscout/CLAUDE.md')return true;
  if(CONTENT_PREFIXES.some(prefix=>path.startsWith(prefix)))return true;
  // Exact static extensions only: jarvis-assets/*.mjs, foresight-assets/*.mjs
  // and site-nav/*.mjs remain protected along with all unknown code/config.
  return path.startsWith('sites/agiscorecard/')&&/\.(?:html|md|txt|xml)$/.test(path);
}

function git(args,{allowFailure=false}={}){
  const result=spawnSync('git',args,{encoding:'utf8',maxBuffer:32*1024*1024});
  if(result.error||result.signal||(!allowFailure&&result.status!==0)){
    // Git errors can contain remote URLs. Report the operation, never dump the
    // environment, git configuration, credential-bearing URLs or fetch output.
    throw new Error(`Git ${args[0]} failed; refusing release freshness approval.`);
  }
  return result;
}
function commit(ref){const sha=git(['rev-parse','--verify',`${ref}^{commit}`]).stdout.trim();if(!SHA.test(sha))throw new Error(`Invalid commit identity for ${ref}.`);return sha;}

const ALLOWED_SKILL_SYMLINKS=new Set([
  'ai-seo',
  'analytics',
  'attribution',
  'content-strategy',
  'cro',
  'marketing-loops',
  'product-marketing',
  'seo-audit',
  'social',
  'video',
]);

export function isAllowedSkillSymlink(path,target){
  if(typeof path!=='string'||typeof target!=='string')return false;
  const match=/^\.agents\/skills\/([a-z0-9-]+)$/.exec(path);
  if(!match||!ALLOWED_SKILL_SYMLINKS.has(match[1]))return false;
  return target===`../vendor/marketingskills/skills/${match[1]}`;
}

function rejectAliases(sha){
  const entries=git(['ls-tree','-r','-z',sha]).stdout.split('\0').filter(Boolean);
  for(const entry of entries){
    if(!/^(?:120000|160000) /.test(entry))continue;
    const match=/^(120000|160000) (blob|commit) ([0-9a-f]{40})\t([\s\S]+)$/.exec(entry);
    if(!match)throw new Error('A symlink or gitlink exists in the source tree; main advancement requires the exact shared guard.');
    const [,mode,type,oid,path]=match;
    if(mode==='160000'||type!=='blob')throw new Error('A symlink or gitlink exists in the source tree; main advancement requires the exact shared guard.');
    const target=git(['cat-file','-p',oid]).stdout;
    if(!isAllowedSkillSymlink(path,target))throw new Error('A symlink or gitlink exists in the source tree; main advancement requires the exact shared guard.');
  }
}

export function parseReleaseDiff(raw){
  const tokens=raw.split('\0');if(tokens.at(-1)==='')tokens.pop();
  if(tokens.length%2!==0)throw new Error('Unrecognized NUL-delimited git diff.');
  const changes=[];
  for(let i=0;i<tokens.length;i+=2){
    const match=/^:(\d{6}) (\d{6}) ([0-9a-f]{40}) ([0-9a-f]{40}) ([AMD])$/.exec(tokens[i]);
    if(!match)throw new Error('Unsupported change type in release diff.');
    const [,before,after,,,status]=match,path=tokens[i+1];
    if(!['000000','100644'].includes(before)||!['000000','100644'].includes(after))throw new Error('Only regular non-executable content files may change during a BPJ build.');
    if((status==='A'&&before!=='000000')||(status==='D'&&after!=='000000')||(status==='M'&&(before!=='100644'||after!=='100644')))throw new Error('Unexpected file modes in release diff.');
    changes.push({path,status});
  }
  return changes;
}

export function checkReleaseInputs(env=process.env){
  if(env.GITHUB_REF!=='refs/heads/main')throw new Error('Production deployment requires refs/heads/main.');
  const built=env.DEPLOY_SHA;
  if(!SHA.test(built||''))throw new Error('Missing or invalid built release SHA.');
  const root=git(['rev-parse','--show-toplevel']).stdout.trim();
  if(realpathSync(root)!==realpathSync(process.cwd()))throw new Error('Run the BPJ release-input guard from the repository root.');
  // A cached origin/main must never substitute for a failed fresh fetch.
  git(['fetch','--no-tags','origin','+refs/heads/main:refs/remotes/origin/main']);
  const head=commit('HEAD'),tip=commit('refs/remotes/origin/main');
  if(head!==built)throw new Error(`Checkout changed during build (built=${built} head=${head} checked_main=${tip}).`);
  const ancestry=git(['merge-base','--is-ancestor',built,tip],{allowFailure:true});
  if(ancestry.status!==0)throw new Error(`Fetched main is not a descendant of the built source (built=${built} checked_main=${tip}).`);
  let accepted=[];
  if(tip!==built){
    // A protected dependency could otherwise be a symlink to allowed content.
    // The current repo has none; fail closed if that assumption ever changes.
    rejectAliases(built);rejectAliases(tip);
    const raw=git(['diff','--raw','--full-index','--no-abbrev','--no-renames','--no-ext-diff','--no-textconv','-z',built,tip,'--']).stdout;
    const changes=parseReleaseDiff(raw),blocked=changes.filter(change=>!allowedReleasePath(change.path));
    if(blocked.length)throw new Error(`Main changed protected or unknown BPJ release inputs: ${JSON.stringify(blocked.map(change=>change.path))} (built=${built} checked_main=${tip}).`);
    accepted=changes.map(change=>change.path);
  }
  // stdout is a receipt, not a mutation of GITHUB_OUTPUT or generated artifacts.
  console.log(`BPJ release input check passed: built=${built} checked_main=${tip}`);
  console.log(`Accepted unrelated content/release-note paths: ${JSON.stringify(accepted)}`);
  return {built,checkedMain:tip,acceptedPaths:accepted};
}

if(process.argv[1]&&pathToFileURL(process.argv[1]).href===import.meta.url){
  try{checkReleaseInputs();}catch(error){console.error(`::error::${error.message}`);process.exitCode=1;}
}
