// Replay the complete example locally and compare the program output with its saved result.
import {readFileSync} from 'node:fs'
import {spawnSync} from 'node:child_process'
import {fileURLToPath} from 'node:url'
import {isDeepStrictEqual} from 'node:util'

const here=fileURLToPath(new URL('.',import.meta.url))
const steps=[
  [
    "Safe fallback",
    [
      "wait.mjs",
      "examples/early.json",
      "--json"
    ],
    "json"
  ],
  [
    "Fallback expired",
    [
      "wait.mjs",
      "examples/late.json",
      "--json"
    ],
    "json"
  ],
  [
    "Both expired",
    [
      "wait.mjs",
      "examples/closed.json",
      "--json"
    ],
    "json"
  ]
]
const run=()=>{
  const all=[]
  for(const [name,args,format] of steps){
    const p=spawnSync(process.execPath,args,{cwd:here,stdio:['ignore','pipe','pipe'],encoding:'utf8',timeout:40000})
    if(p.error || ![0,1,2,3].includes(p.status))throw Error()
    const result=format==='json'? JSON.parse(p.stdout):p.stdout.trim().split(/\r?\n/)
    all.push({case:name,arguments:args,exit:p.status,result})
  }
  return all
}
try{
  if(![undefined,'--json'].includes(process.argv[2])||process.argv.length>3)throw Error()
  const rows=run()
  if(!isDeepStrictEqual(rows,JSON.parse(readFileSync(new URL('docs/results.json',import.meta.url),'utf8'))))throw Error()
  if(process.argv[2]==='--json')console.log(JSON.stringify(rows,null,2))
  else{
    console.log("Waiting two minutes risks $50. Waiting six risks $1,150 against the same immediate option.")
    for(const r of rows)console.log('Matched '+r.case+' · exit '+r.exit)
    console.log('Read docs/operator-guide.md before adapting the example.')
  }
}catch{
  console.error('Use node try-case.mjs [--json] in an unmodified copy. Check the runtime and original files.')
  process.exitCode=1
}
