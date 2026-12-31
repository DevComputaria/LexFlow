import { existsSync, readFileSync } from "node:fs";
import { resolve, dirname } from "node:path";
import { fileURLToPath } from "node:url";
import { load } from "js-yaml";

const roots = [
  resolve(process.cwd(), "semantic", "catalogs"),
  resolve(dirname(fileURLToPath(import.meta.url)), "..", "..", "..", "semantic", "catalogs"),
];
const files = {"bcb-rc-16":"rc16-sbvr.yaml", "bcb-rc-17":"rc17-sbvr.yaml"} as const;
type Id = keyof typeof files;
type Formulation = {candidateId:string; reviewStatus:string; promotion:string; ambiguityRefs:string[];};
type Model={schemaVersion:string;status:string;reviewStatus:string;counts:{candidates:number};formulations:Formulation[];
  vocabulary:unknown;source:unknown;ambiguities:{id:string}[]};
const cache=new Map<Id,Model>();

export function getSemanticModel(id:string):Model|undefined {
  if(!Object.hasOwn(files,id))return undefined;
  const key=id as Id;
  const existing=cache.get(key);if(existing)return existing;
  const path=roots.map(root=>resolve(root,files[key])).find(existsSync);
  if(!path)throw new Error("semantic model unavailable");
  const c=load(readFileSync(path,"utf8")) as Model;
  if(c?.schemaVersion!=="lexflow-sbvr-draft/v1"||c.status!=="draft"||c.reviewStatus!=="pending"||
     !Array.isArray(c.formulations)||c.formulations.length!==c.counts?.candidates||
     c.formulations.some(f=>f.reviewStatus!=="pending"||f.promotion!=="blocked")||
     !Array.isArray(c.ambiguities))throw new Error("invalid semantic model");
  cache.set(key,c);return c;
}
export function listSemanticModels(){
  return Object.keys(files).map(id=>{const c=getSemanticModel(id)!;return {id,schemaVersion:c.schemaVersion,status:c.status,counts:c.counts}});
}
export function getSemanticCandidate(id:string,candidateId:string){
  const c=getSemanticModel(id);const f=c?.formulations.find(x=>x.candidateId===candidateId);
  if(!c||!f)return undefined;
  return {schemaVersion:c.schemaVersion,status:c.status,reviewStatus:c.reviewStatus,source:c.source,
          formulation:f,ambiguities:c.ambiguities.filter(a=>f.ambiguityRefs.includes(a.id))};
}
