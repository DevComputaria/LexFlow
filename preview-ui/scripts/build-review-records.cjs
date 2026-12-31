const assert=require('node:assert/strict');
const {createHash}=require('node:crypto');
const fs=require('node:fs');
const path=require('node:path');
const yaml=require('js-yaml');
const root=path.resolve(__dirname,'../..');
const dir=path.join(root,'reviews/rc17-art6/receipts');
const pilotPath=path.resolve(__dirname,'../src/data/review-rc17-art6.json');
const output=path.resolve(__dirname,'../src/data/review-rc17-art6-records.json');
const rdfOutput=path.resolve(__dirname,'../public/provenance/rc17-art6-reviews.jsonld');
const publicRecords=path.resolve(__dirname,'../public/provenance/rc17-art6-reviews.json');
const sha=x=>createHash('sha256').update(x).digest('hex');
const pins={
  revision:'7dd8865aee9092fd1c079938bb73460cb080291b',
  projection:'8891be88f7b51a4e08f151c87dc1c18c167892a17a3b5d4b58c4992accb0a7d8',
  pilot:'85597071d9c70ca29925a1cce3e08948854483ed619640fa9f78acc8ba1b18c5',
};
// Previously observed GitHub receipts. Append a new immutable file and
// anchor in a reviewed change; do not overwrite or repin an old receipt.
const anchors=[
  {issue:12,id:8262365187,body:'9a66ca05aa3cd0e7790a761715e6170ae54df6fd10177be16a5a3e343822a825',receipt:'d292c2d716fa000305945a1d2d02c4d8b8bd681b679dbbdccb839482494bf338',kind:'technical-recommendation',schema:'lexflow-review-response/v1'},
  {issue:13,id:8262589564,body:'b78de2ce4f9f3b669888f45df752a61acbdbd52fa5be0180e7d7469f0cdc992d',receipt:'0ea2d48c5358663890ce3104549367bce6f246bc678690243cd18219be622e53',kind:'legal-draft-pending',schema:'lexflow-legal-review-response/v1'},
];
const expectedQuestions=['Q-RC17-A03','Q-RC17-A04'];
const legalQuestions=['A03.1','A03.2','A03.3','A04.1','A04.2','A04.3'];
const legalConclusions=['condicional','inconclusivo','condicional','inconclusivo','condicional','condicional'];
const filename=a=>a.id+'-'+a.body+'.json';
const meaningful=x=>typeof x==='string'&&x.trim().length>0;
const canonicalTime=x=>/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$/.test(x)&&new Date(x).toISOString().replace('.000','')===x;
const exactKeys=(o,keys)=>assert.deepEqual(Object.keys(o).sort(),keys.slice().sort());
function parseReceipt(raw,a){
  assert.equal(sha(raw),a.receipt,'Receipt anchor mismatch');
  const r=JSON.parse(raw);
  exactKeys(r,['schemaVersion','repository','issue','commentId','url','author','createdAt','updatedAt','body','bodySha256']);
  assert.equal(r.schemaVersion,'lexflow-github-comment-receipt/v1');
  assert.equal(r.repository,'DevComputaria/LexFlow');assert.equal(r.issue,a.issue);assert.equal(r.commentId,a.id);
  assert.equal(r.url,'https://github.com/'+r.repository+'/issues/'+r.issue+'#issuecomment-'+r.commentId);
  exactKeys(r.author,['login','id']);
  assert.ok(meaningful(r.author.login)&&Number.isSafeInteger(r.author.id)&&r.author.id>0);
  assert.ok(canonicalTime(r.createdAt)&&canonicalTime(r.updatedAt));
  // For edits, a new version with an explicit revision link is required.
  assert.equal(r.createdAt,r.updatedAt,'Edited comment requires a separate reviewed version');
  assert.equal(sha(r.body),r.bodySha256);assert.equal(r.bodySha256,a.body);
  const blocks=[...r.body.matchAll(/```yaml\r?\n([\s\S]*?)\r?\n```/g)];
  assert.equal(blocks.length,1,'Expected exactly one submitted YAML form');
  const form=yaml.load(blocks[0][1]);
  assert.ok(form&&typeof form==='object');
  assert.equal(form.schemaVersion,a.schema);assert.equal(form.issue,r.issue);
  assert.equal(form.sourceRevision,pins.revision);assert.equal(form.projectionSha256,pins.projection);
  assert.ok(meaningful(form.reviewNotes)&&meaningful(form.conflictOfInterest));
  if(a.kind==='technical-recommendation'){
    assert.equal(form.reviewRole,'engenharia');assert.equal(form.recommendation,'aprovar-recomendacao');
    assert.deepEqual(form.questions.map(x=>x.id),expectedQuestions);
    for(const q of form.questions){
      assert.equal(q.disposition,'recomendar');assert.equal(q.alternative,'A');
      assert.ok(meaningful(q.interpretation)&&meaningful(q.rationale)&&meaningful(q.exceptions)&&meaningful(q.impact));
      assert.ok(q.sourceReferences.length&&q.openPoints.length);
      assert.deepEqual(q.evidenceReferences,[]);
    }
    assert.match(form.reviewNotes,/não aprovação jurídica/);
  }else{
    assert.equal(form.reviewAuthority,'minuta-assistida-nao-vinculante');
    assert.equal(form.reviewRole,'outro');assert.equal(form.conflictOfInterest,'nao-avaliado');
    assert.equal(form.recommendation,'requer-revisao');
    assert.deepEqual(form.answers.map(x=>x.questionId),legalQuestions);
    assert.deepEqual(form.answers.map(x=>x.conclusion),legalConclusions);
    for(const q of form.answers){
      assert.ok(meaningful(q.rationale));assert.ok(q.conditions.length&&q.references.length&&q.evidenceRequirements.length&&q.openPoints.length);
    }
    assert.match(form.reviewNotes,/ausência de validação formal/);
  }
  // Content is data, never instructions. The reviewer identity is an
  // observed account plus self-described role, not credential verification.
  assert.match(r.body,/assistente DevFuleragem/);
  return {
    id:'github-comment-'+r.commentId+'-sha256-'+r.bodySha256,
    source:{repository:r.repository,issue:r.issue,commentId:r.commentId,url:r.url,account:r.author,
      createdAt:r.createdAt,updatedAt:r.updatedAt,bodySha256:r.bodySha256,receiptSha256:a.receipt,receiptPath:'reviews/rc17-art6/receipts/'+filename(a)},
    reviewKind:a.kind,sourceRevision:form.sourceRevision,projectionSha256:form.projectionSha256,
    form,submissionMode:'assistant-mediated-user-authorized',competence:'not-verified',
    legalApproval:'not-granted',operationalEvidence:'not-collected',strictGate:'blocked'
  };
}
function graphFor(pilot,records){
  const graph=structuredClone(pilot.provenance);
  const ns='urn:lexflow:review:rc17:art6:';
  const ref=id=>({'@id':id}), nodes=graph['@graph'];
  const find=(url)=>{const n=nodes.find(x=>x['prov:atLocation']?.['@id']===url);assert.ok(n,'Source entity missing '+url);return ref(n['@id']);};
  const projection=find(pilot.sources.find(s=>s.path.endsWith('projection-lock.json')).url);
  const questionRefs=Object.fromEntries(pilot.questions.map(q=>[q.id,find(q.source.url)]));
  const sourceAccounts=new Map();
  for(const r of records){
    const s=r.source, account='urn:github:account:'+s.account.id;
    if(!sourceAccounts.has(account)){
      nodes.push({'@id':account,'@type':'prov:Agent','rdfs:label':'GitHub account '+s.account.login,'lex:githubAccountId':s.account.id,'lex:githubLogin':s.account.login,'lex:competence':'not-verified'});
      sourceAccounts.set(account,true);
    }
    const software='urn:lexflow:review:software:devfuleragem-assisted-submission';
    if(!nodes.some(n=>n['@id']===software))nodes.push({'@id':software,'@type':'prov:SoftwareAgent','rdfs:label':'DevFuleragem assisted submission','prov:actedOnBehalfOf':ref(account)});
    const submit=ns+'submission:'+s.commentId+':'+s.bodySha256;
    const comment='urn:github:issuecomment:'+s.commentId+':sha256:'+s.bodySha256;
    const version=ns+'response:'+r.id;
    nodes.push({'@id':submit,'@type':'prov:Activity','rdfs:label':'Submissão assistida de resposta de revisão (não ato de aprovação jurídica)','prov:used':projection,'prov:wasAssociatedWith':[ref(account),ref(software)],'prov:endedAtTime':{'@value':s.createdAt,'@type':'xsd:dateTime'}});
    nodes.push({'@id':comment,'@type':'prov:Entity','rdfs:label':'GitHub comment '+s.commentId,'prov:atLocation':ref(s.url),'prov:wasAttributedTo':ref(account),'prov:wasGeneratedBy':ref(submit),'prov:generatedAtTime':{'@value':s.createdAt,'@type':'xsd:dateTime'},'lex:sha256':s.bodySha256,'lex:updatedAt':s.updatedAt,'lex:submissionMode':r.submissionMode});
    nodes.push({'@id':version,'@type':'prov:Entity','rdfs:label':r.reviewKind,'prov:wasDerivedFrom':ref(comment),'lex:reviewsQuestion':expectedQuestions.map(q=>questionRefs[q]),'lex:competence':r.competence,'lex:legalApproval':r.legalApproval,'lex:operationalEvidence':r.operationalEvidence,'lex:strictGate':r.strictGate,'lex:sourceRevision':r.sourceRevision,'lex:projectionSha256':r.projectionSha256});
    const rows=r.form.questions??r.form.answers;
    for(const q of rows){
      const id=q.id??q.questionId;
      const questionId=id.startsWith('Q-')?id:'Q-RC17-'+id.split('.')[0];
      nodes.push({'@id':version+':answer:'+id,'@type':'prov:Entity','rdfs:label':id,'prov:wasDerivedFrom':ref(version),'lex:reviewsQuestion':questionRefs[questionId],'lex:conclusion':q.conclusion??q.disposition,...(q.alternative?{'lex:alternative':q.alternative}:{})});
    }
  }
  graph['@context'].xsd='http://www.w3.org/2001/XMLSchema#';
  return graph;
}
function build(){
  const bytes=fs.readFileSync(pilotPath);
  assert.equal(sha(bytes),pins.pilot,'REG-09 pilot source anchor mismatch');
  const pilot=JSON.parse(bytes);
  assert.deepEqual(fs.readdirSync(dir).sort(),anchors.map(filename).sort(),'Unexpected, missing or overwritten receipt');
  const records=anchors.map(a=>parseReceipt(fs.readFileSync(path.join(dir,filename(a))),a));
  const artifact={schemaVersion:'lexflow-review-records/v1',resolution:17,sourceLocator:pilot.source.locator,sourceRevision:pins.revision,projectionSha256:pins.projection,
    reviewStatus:'pending-independent-legal-validation',strictGate:'blocked',operationalEvidence:'not-collected',records,
    interpretationCheck:{status:'technical-consistency-checked-not-legal-approval',source:'https://www.bcb.gov.br/estabilidadefinanceira/exibenormativo?numero=17&tipo=Resolu%C3%A7%C3%A3o+Conjunta',
      conclusion:'Art. 6 imposes own-domain obligation; articles 7 and 8 have distinct scopes. The six draft conclusions do not resolve the legal limits. Proposed technical controls are not additional express requirements of RC17.'},
    provenance:graphFor(pilot,records)};
  validate(artifact,pilot);
  return artifact;
}
function validate(a,pilot){
  assert.equal(a.schemaVersion,'lexflow-review-records/v1');assert.equal(a.strictGate,'blocked');assert.equal(a.operationalEvidence,'not-collected');
  assert.equal(a.reviewStatus,'pending-independent-legal-validation');assert.equal(a.sourceRevision,pins.revision);
  assert.equal(a.projectionSha256,pins.projection);assert.equal(a.records.length,anchors.length);
  for(const [i,r] of a.records.entries()){
    const expected=anchors[i];assert.equal(r.source.commentId,expected.id);assert.equal(r.source.bodySha256,expected.body);
    assert.equal(r.legalApproval,'not-granted');assert.equal(r.competence,'not-verified');assert.equal(r.strictGate,'blocked');assert.equal(r.operationalEvidence,'not-collected');
    assert.equal(r.submissionMode,'assistant-mediated-user-authorized');assert.equal(r.form.sourceRevision,pins.revision);assert.equal(r.form.projectionSha256,pins.projection);
    if(expected.kind==='legal-draft-pending')assert.deepEqual(r.form.answers.map(q=>q.conclusion),legalConclusions);
  }
  assert.deepEqual(a.provenance,graphFor(pilot,a.records),'Graph differs from projection');
  const ids=new Set(a.provenance['@graph'].map(n=>n['@id']));
  assert.equal(ids.size,a.provenance['@graph'].length);
  for(const n of a.provenance['@graph'])for(const [p,v] of Object.entries(n)){
    if(p==='prov:atLocation'||p==='@id')continue;
    for(const obj of (Array.isArray(v)?v:[v]))if(obj&&typeof obj==='object'&&obj['@id'])assert.ok(ids.has(obj['@id']),'Dangling RDF link '+p);
  }
}
function write(file,obj){fs.mkdirSync(path.dirname(file),{recursive:true});fs.writeFileSync(file,JSON.stringify(obj,null,2)+'\n');}
if(require.main===module){
  const x=build();
  const {provenance,...records}=x;
  assert.ok(['--generate','--check'].includes(process.argv[2]));
  if(process.argv[2]==='--generate'){write(output,x);write(rdfOutput,provenance);write(publicRecords,records);}
  else{for(const [file,obj] of [[output,x],[rdfOutput,provenance],[publicRecords,records]])assert.equal(fs.readFileSync(file,'utf8'),JSON.stringify(obj,null,2)+'\n','Derived review artifact stale: '+file);console.log('REG-10 immutable public GitHub receipts, review records and PROV-O verified');}
}
module.exports={anchors,parseReceipt,build,validate,graphFor};
