const assert = require('node:assert/strict');
const { createHash } = require('node:crypto');
const { execFileSync } = require('node:child_process');
const fs = require('node:fs');
const path = require('node:path');
const yaml = require('js-yaml');

const root = path.resolve(__dirname, '../..');
const bundleAnchor = '85597071d9c70ca29925a1cce3e08948854483ed619640fa9f78acc8ba1b18c5';
const output = path.resolve(__dirname, '../src/data/review-rc17-art6.json');
const rdfOutput=path.resolve(__dirname,'../public/provenance/rc17-art6.jsonld');
const pins = {
  navigator: { repository: 'DevComputaria/bacen-navigator', revision: 'd90a70467029428b11d4e0d101d40e6b4a8b9c98' },
  lexflow: { repository: 'DevComputaria/LexFlow', revision: '68ef83008526d670380c155743282383bf5099f4' },
  prd: { repository: 'DevComputaria/prd-as-code', revision: '7dd8865aee9092fd1c079938bb73460cb080291b' },
};
const locked = {
  manifest: 'c4ce649cc00e6eac18fa6476c8b13483d6a9a09722e1ba5f378bfbf180176cf6',
  snapshot: 'c007bc4de5fba5a8153375b018201cb73c1e1ba382357070d9c69257a989cd9d',
  normative: '035594798bc0d3a636b8ab7de2596c31e93993e65a44cf895d243aae9eec3e36',
  semantic: 'c8e3f947c8c852e8ab8079254b3ee223d37e428a54b5809237caa0cb174ce4c0',
  projection: '8891be88f7b51a4e08f151c87dc1c18c167892a17a3b5d4b58c4992accb0a7d8',
};
const manifestPath = 'docs/provenance/v1/2025/normativos_52767/' + locked.snapshot + '.manifest.json';
const snapshotPath = manifestPath.replace('.manifest.json', '.snapshot.json');
const normativePath = 'normative/catalogs/rc17-normative-catalog.yaml';
const semanticPath = 'semantic/catalogs/rc17-sbvr.yaml';
const prdPath = 'examples/regulatory-v2/rc-17-2025/';
const sha = b => createHash('sha256').update(b).digest('hex');
const git = (repo, pin, file) => execFileSync('git', ['-C', repo, 'show', pin.revision+':'+file], {maxBuffer: 16*1024*1024});
const json = b => JSON.parse(b.toString('utf8'));
const yml = b => yaml.load(b.toString('utf8'));
const expectedCandidates = ['base','email','link'].map(s => 'RC17-art-6-caput-'+s);
const expectedQuestions = ['Q-RC17-A03','Q-RC17-A04'];
const expectedRequirements = ['REQ-RC17-R12','REQ-RC17-art-6-caput-email-CONSTRAINT','REQ-RC17-art-6-caput-link-CONSTRAINT'];
const ids = (items, key) => items.map(x=>x[key]).sort();
function record(system, file, bytes) {
  return {system, repository: pins[system].repository, revision: pins[system].revision, path: file, sha256: sha(bytes), url: 'https://github.com/'+pins[system].repository+'/blob/'+pins[system].revision+'/'+file};
}
function readInputs(navigator, prd, lexflow=root) {
  const repos={navigator,prd,lexflow};
  const bytes=(system,file,hash)=>{
    const b=git(repos[system],pins[system],file);
    if(hash)assert.equal(sha(b),hash,'Source digest mismatch: '+file);
    return b;
  };
  const mb=bytes('navigator',manifestPath,locked.manifest), sb=bytes('navigator',snapshotPath,locked.snapshot);
  const m=json(mb);
  assert.equal(m.revision.snapshotSha256,locked.snapshot);
  assert.equal(m.act.number,17);
  assert.equal(sha(sb),m.revision.snapshotSha256);
  const nb=bytes('lexflow',normativePath,locked.normative), semBytes=bytes('lexflow',semanticPath,locked.semantic);
  const n=yml(nb), sem=yml(semBytes);
  assert.equal(sem.source.catalogSha256,locked.normative);
  assert.equal(n.source.navigatorCommit,pins.navigator.revision);
  assert.equal(n.source.navigatorManifestSha256,locked.manifest);
  const lb=bytes('prd',prdPath+'projection-lock.json',locked.projection), lock=json(lb);
  assert.equal(lock.sourceLock.lexflow.commit,pins.lexflow.revision);
  assert.equal(lock.sourceLock.lexflow.semanticSha256,locked.semantic);
  assert.equal(lock.sourceLock.navigator.manifestSha256,locked.manifest);
  assert.equal(lock.sourceLock.navigator.snapshotSha256,locked.snapshot);
  const source = m.fragments.find(f=>f.id==='art-6-caput');
  const clause = n.clauses.find(f=>f.id===source.id);
  const fragment = lock.fragments.find(f=>f.id===source.id);
  assert.equal(sha(source.text),source.sha256);
  for(const f of [clause,fragment]){
    assert.equal(f.sourceText,source.text);assert.equal(f.sourceTextSha256,source.sha256);
    assert.equal(f.sourceRawBlockSha256,source.raw_block_sha256);
    assert.equal(f.sourceLocator,m.source.documentKey+'#'+source.id);
  }
  const sources = [record('navigator',manifestPath,mb),record('navigator',snapshotPath,sb),record('lexflow',normativePath,nb),record('lexflow',semanticPath,semBytes),record('prd',prdPath+'projection-lock.json',lb)];
  function artifact(file){
    const digest=lock.artifactHashes[file];assert.match(digest,/^[a-f0-9]{64}$/);
    const b=bytes('prd',prdPath+'product/'+file,digest);const s=record('prd',prdPath+'product/'+file,b);sources.push(s);return {body:yml(b),source:s};
  }
  const candidates=lock.candidates.filter(c=>c.sourceFragment===source.id);
  assert.deepEqual(ids(candidates,'candidateId'),expectedCandidates.slice().sort());
  const candidateRows=candidates.map(c=>{
    const f=sem.formulations.find(f=>f.candidateId===c.candidateId);
    const {body:a,source:p}=artifact('rules/'+c.id+'.yaml');
    assert.equal(f.formalizationStatus,'partial');assert.equal(f.reviewStatus,'pending');
    assert.equal(c.formalizationStatus,'partial');assert.equal(a.metadata.status,'draft');
    assert.equal(a.spec.sourceIdentity.identifier,c.candidateId);assert.equal(a.spec.sourceIdentity.sourceTextSha256,source.sha256);
    assert.deepEqual(a.spec.review.questionRefs,expectedQuestions);assert.deepEqual(a.spec.review.limitations,f.limitations);
    assert.equal(a.spec.review.completeness,'partial');assert.equal(a.spec.review.status,'pending');
    return {id:c.candidateId,prdId:c.id,statement:a.spec.statement,modality:f.modality,status:'partial',reviewStatus:'pending',questionRefs:a.spec.review.questionRefs,limitations:f.limitations,condition:c.condition,source:p};
  });
  const questions=lock.ambiguities.filter(q=>q.fragmentRefs.includes(source.id));
  assert.deepEqual(ids(questions,'prdId'),expectedQuestions);
  const questionRows=questions.map(q=>{
    const {body:a,source:p}=artifact('questions/'+q.prdId+'.yaml');
    assert.equal(q.reviewStatus,'pending');assert.equal(q.assignedReviewer,null);assert.equal(q.resolution,null);
    assert.equal(a.spec.blocking,true);assert.equal(a.spec.question,q.question);assert.deepEqual(a.spec.suggestions,q.reviewAlternatives);
    return {id:q.prdId,question:q.question,alternatives:q.reviewAlternatives,impact:q.impact,reviewRole:q.reviewRole,status:'pending',blocking:true,source:p};
  });
  const requirements=lock.requirements.filter(r=>r.sourceFragments.includes(source.id));
  assert.deepEqual(ids(requirements,'id'),expectedRequirements.slice().sort());
  const {body:d,source:decisionSource}=artifact('decisions/DEC-RC17-R12.yaml');
  assert.equal(d.metadata.status,'draft');assert.deepEqual(d.links.filter(l=>l.relation==='satisfies').map(l=>l.target),['REQ-RC17-R12']);
  const behaviorFile='behaviors/rc-17-r12.feature';
  const behaviorBytes=bytes('prd',prdPath+'product/'+behaviorFile,lock.artifactHashes[behaviorFile]);
  const featureSource=record('prd',prdPath+'product/'+behaviorFile,behaviorBytes);sources.push(featureSource);
  const feature=behaviorBytes.toString();
  assert.ok(feature.includes('@requirement_REQ-RC17-R12'));
  const cases=d.spec.cases.map(c=>{
    const rows=d.spec.rules.filter(r=>Object.entries(r.when).every(([k,v])=>c.input[k]===v));
    assert.equal(rows.length,1);assert.equal(rows[0].then,c.expected);assert.ok(feature.includes('@scenario_'+c.scenario));
    return {id:c.id,scenario:c.scenario,input:c.input.resultadoDominio,expected:c.expected,requirementId:'REQ-RC17-R12'};
  });
  assert.equal(cases.length,3);
  const requirementRows=requirements.map(r=>{
    const {body:a,source:p}=artifact('requirements/'+r.id+'.yaml');
    assert.equal(a.spec.category,r.category);assert.equal(a.metadata.status,'draft');
    return {id:r.id,category:r.category,statement:a.spec.statement,candidateIds:r.candidateIds,caseIds:cases.filter(c=>c.requirementId===r.id).map(c=>c.id),operationalEvidence:'not-collected',source:p};
  });
  return {schemaVersion:'lexflow-review-pilot/v1',legacyRuleId:'bcb-rc-17-r12',resolution:17,source:{id:source.id,locator:fragment.sourceLocator,text:source.text,textSha256:source.sha256,rawBlockSha256:source.raw_block_sha256,snapshotSha256:locked.snapshot,manifestUrl:sources[0].url,officialUrl:m.source.officialUrl},sources,candidates:candidateRows,questions:questionRows,requirements:requirementRows,decision:{id:d.metadata.id,source:decisionSource,featureSource,cases,scope:'declared-model-cases-not-operational-execution'},strictReview:'blocked',operationalEvidence:'not-collected'};
}

const ns='urn:lexflow:review:rc17:art6:';
const ir=s=>ns+s;
function provenance(data){
  const entities=[];
  const entity=(id,label,extra={})=>{entities.push({'@id':id,'@type':'prov:Entity','rdfs:label':label,...extra});return id;};
  const ref=id=>({'@id':id});
  const sourceId=s=>ir('source:'+s.system+':'+s.revision+':'+s.sha256);
  for(const s of data.sources)entity(sourceId(s),s.path,{'prov:atLocation':ref(s.url),'lex:sha256':s.sha256,'lex:revision':s.revision});
  const snapshot=sourceId(data.sources.find(s=>s.path===snapshotPath));
  const manifest=sourceId(data.sources.find(s=>s.path===manifestPath));
  const norm=sourceId(data.sources.find(s=>s.path===normativePath));
  const semantic=sourceId(data.sources.find(s=>s.path===semanticPath));
  const fragment=entity(ir('fragment:'+data.source.textSha256),'RC 17 Art. 6 caput',{'prov:wasDerivedFrom':[ref(snapshot),ref(manifest)],'lex:sha256':data.source.textSha256,'lex:sourceLocator':data.source.locator});
  const find=id=>entities.find(e=>e['@id']===id);
  find(norm)['prov:wasDerivedFrom']=[ref(manifest)];
  find(semantic)['prov:wasDerivedFrom']=[ref(norm)];
  const candidateIds=new Map();
  for(const c of data.candidates){
    const lexId=entity(ir('candidate:'+pins.lexflow.revision+':'+c.id),c.id,{'prov:wasDerivedFrom':[ref(semantic),ref(fragment)],'lex:reviewStatus':'pending','lex:formalizationStatus':'partial'});
    const prdId=sourceId(c.source);find(prdId)['prov:wasDerivedFrom']=[ref(lexId)];candidateIds.set(c.id,prdId);
  }
  for(const q of data.questions){const id=sourceId(q.source);find(id)['prov:wasDerivedFrom']=[ref(semantic)];find(id)['lex:reviewStatus']='pending';}
  for(const r of data.requirements){const id=sourceId(r.source);find(id)['prov:wasDerivedFrom']=r.candidateIds.map(c=>ref(candidateIds.get(c)));find(id)['lex:category']=r.category;find(id)['lex:operationalEvidence']='not-collected';}
  const decision=sourceId(data.decision.source),feature=sourceId(data.decision.featureSource);
  // Decision and Gherkin are historical artefacts, not products of v2 rules
  // or records of actual service executions. Scope links use local vocabulary.
  for(const c of data.decision.cases)entity(ir('case:'+pins.prd.revision+':'+c.id),c.id,{'prov:wasDerivedFrom':[ref(decision),ref(feature)],'lex:caseKind':'declared-model-case','lex:expected':c.expected,'lex:verifiesModelOf':ref(sourceId(data.requirements.find(r=>r.id===c.requirementId).source))});
  const contentHash=sha(JSON.stringify(data)),activity=ir('activity:export-v1:'+contentHash),agent=ir('software:review-exporter-v1');
  entities.push({'@id':agent,'@type':'prov:SoftwareAgent','rdfs:label':'LexFlow deterministic review exporter v1'});
  entities.push({'@id':activity,'@type':'prov:Activity','rdfs:label':'Materializar pacote de revisão fixado','prov:used':data.sources.map(s=>ref(sourceId(s))),'prov:wasAssociatedWith':ref(agent)});
  entity(ir('bundle:'+contentHash),'Pacote de revisão RC17 Art. 6',{'prov:wasGeneratedBy':ref(activity),'lex:sha256':contentHash,'lex:reviewStatus':'blocked','lex:operationalEvidence':'not-collected'});
  return {'@context':{prov:'http://www.w3.org/ns/prov#',rdfs:'http://www.w3.org/2000/01/rdf-schema#',lex:'https://github.com/DevComputaria/LexFlow#'},'@graph':entities};
}
function validate(data) {
  const {provenance:graph,...payload}=data;
  assert.deepEqual(ids(payload.candidates,'id'),expectedCandidates.slice().sort());
  assert.deepEqual(ids(payload.questions,'id'),expectedQuestions);
  assert.deepEqual(ids(payload.requirements,'id'),expectedRequirements.slice().sort());
  assert.equal(sha(payload.source.text),payload.source.textSha256);
  for(const key of ['manifest','snapshot','normative','semantic','projection'])assert.ok(payload.sources.some(s=>s.sha256===locked[key]),'Missing pinned '+key);
  assert.ok(payload.candidates.every(c=>c.status==='partial'&&c.reviewStatus==='pending'&&c.questionRefs.length===2));
  assert.ok(payload.questions.every(q=>q.blocking===true&&q.status==='pending'));
  assert.equal(payload.strictReview,'blocked');assert.equal(payload.operationalEvidence,'not-collected');
  assert.equal(payload.decision.cases.length,3);assert.equal(payload.decision.scope,'declared-model-cases-not-operational-execution');
  assert.ok(payload.requirements.every(r=>r.operationalEvidence==='not-collected'&&(r.category==='functional'?r.caseIds.length===3:r.caseIds.length===0)));
  assert.deepEqual(graph,provenance(payload),'Provenance graph is not the deterministic projection');
  const idSet=new Set(graph['@graph'].map(e=>e['@id']));
  assert.equal(idSet.size,graph['@graph'].length);
  for(const e of graph['@graph'])for(const [key,value] of Object.entries(e))if(key.startsWith('prov:')&&key!=='prov:atLocation'){
    for(const r of (Array.isArray(value)?value:[value]))assert.ok(idSet.has(r['@id']),'Dangling PROV reference: '+key);
  }
}
function build(navigator,prd){
  const data=readInputs(navigator,prd);const bundle={...data,provenance:provenance(data)};validate(bundle);return bundle;
}
if(require.main===module){
  const [mode,navigator,prd]=process.argv.slice(2);
  if(mode==='--check'){
    const b=fs.readFileSync(output);assert.equal(sha(b),bundleAnchor,'Review bundle differs from verified anchor');const data=JSON.parse(b);validate(data);
    assert.deepEqual(fs.readFileSync(rdfOutput,'utf8'),JSON.stringify(data.provenance,null,2)+'\n','Standalone JSON-LD differs from verified graph');
    // Current LexFlow source blobs must still match the pinned review inputs.
    // No external repository or moving HEAD is needed for ordinary builds.
    for(const s of data.sources.filter(s=>s.system==='lexflow'))assert.equal(sha(fs.readFileSync(path.join(root,s.path))),s.sha256,'Local source changed: '+s.path);
    if(navigator||prd){assert.ok(navigator&&prd,'Both source repos required');assert.deepEqual(data,build(navigator,prd),'Bundle is not the pinned source projection');}
    console.log('REG-09 review bundle and PROV-O verified'+(navigator?' against pinned repositories':' offline'));
  }else{
    assert.equal(mode,'--generate');assert.ok(navigator&&prd,'Usage: --generate NAVIGATOR PRD');
    const data=build(navigator,prd);
    fs.writeFileSync(output,JSON.stringify(data,null,2)+'\n');
    fs.mkdirSync(path.dirname(rdfOutput),{recursive:true});
    fs.writeFileSync(rdfOutput,JSON.stringify(data.provenance,null,2)+'\n');
  }
}
module.exports={readInputs,provenance,validate,build,locked};
