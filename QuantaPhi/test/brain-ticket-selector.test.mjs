import test from 'node:test';
import assert from 'node:assert/strict';
import {ticketAdmission,filterActiveTickets,MAXIMUM_BACKGROUND_AGE_DAYS} from '../workers/infinity-brain-clock/ticket-selector.mjs';
import {sortCandidates} from '../workers/infinity-brain-clock/queue-order.mjs';
import {checkOwnerRunnerRequest} from '../workers/infinity-brain-clock/runner-request.mjs';
const now=Date.parse('2026-10-17T23:30:00Z');
const day=86400000;
const mk=(id,{days=1,priority=0,status='queued',summary='',blocker='',updatedDays=0,approvedDays,jobId='TASK-1'}={})=>({
 ticket:{id,created_at:now-days*day,updated_at:now-updatedDays*day,request:id},
 jobs:[],
 job:{id:jobId,status,queue_priority:priority,repository:'www-infinity4/QuantaPhi',
  instructions:'Implement verified, bounded UI repair',progress:{summary,blocker,
  ...(approvedDays===undefined?{}:{ownerApprovedAt:new Date(now-approvedDays*day).toISOString()})}}
});
test('legacy Quant AI owner-input blocker is deferred despite numeric priority 95 and fresh updated_at',()=>{
 const quant=mk('IW-20261013-C86DFEA8',{days:4,updatedDays:0,priority:95,status:'blocked',jobId:'TASK-4',summary:'Reader blocker: owner_input_required: Owner must specify the concrete UI files, exact exported function names and signatures for cinema-reel-core.js and the full JSON schema for production/quant-ai-commercial.json.'});
 const fresh=mk('IW-NEW',{days:1,priority:10});
 const snapshot=JSON.stringify([quant,fresh]);
 const sorted=sortCandidates([quant,fresh]);
 assert.equal(sorted[0],quant,'prioritization previously let Quant AI monopolize the reader');
 const filtered=filterActiveTickets(sorted,{now});
 assert.deepEqual(filtered.allowed.map(x=>x.ticket.id),['IW-NEW']);
 assert.deepEqual(filtered.deferred,[{ticketId:'IW-20261013-C86DFEA8',jobId:'TASK-4',reason:'owner_decision_required'}]);
 assert.equal(JSON.stringify([quant,fresh]),snapshot,'selector must not change D1 jobs or receipts');
});
test('background tickets older than seven days yield to current eligible work without deleting old jobs',()=>{
 assert.equal(MAXIMUM_BACKGROUND_AGE_DAYS,7);
 const old=mk('OLD',{days:8,priority:100,updatedDays:0});
 const fresh=mk('NEW',{days:0,priority:0});
 const filtered=filterActiveTickets(sortCandidates([old,fresh]),{now});
 assert.deepEqual(filtered.allowed,[fresh]);
 assert.equal(filtered.deferred[0].reason,'background_ticket_aged_out');
 assert.equal(filtered.deferred[0].ticketId,'OLD');
 assert.equal(old.job.status,'queued');
 assert.equal(ticketAdmission(old,{now,maximumAgeDays:7}).ageDays,8);
});
test('explicit authenticated owner selection overrides aging but not a missing specification or security hold',()=>{
 const old=mk('OLD',{days:40});
 assert.equal(ticketAdmission(old,{now,requested:{ticketId:'OLD',jobId:'TASK-1'}}).reason,'owner_selected');
 assert.equal(ticketAdmission(old,{now,requested:{ticketId:'OLD'}}).reason,'owner_selected');
 const missing=mk('OLD-BLOCKED',{days:40,status:'blocked',summary:'owner_input_required: Owner must specify exact file and schema'});
 assert.equal(ticketAdmission(missing,{now,requested:{ticketId:'OLD-BLOCKED',jobId:'TASK-1'}}).eligible,false);
 const denied=mk('SECURITY',{days:40,status:'blocked',blocker:'security_hold'});
 assert.equal(ticketAdmission(denied,{now,requested:{ticketId:'SECURITY',jobId:'TASK-1'}}).reason,'owner_decision_required');
 assert.equal(checkOwnerRunnerRequest(denied.job,{now}).reason,'owner_decision_required');
});
test('owner-approved old ordinary jobs can run only after actual authorization and existing retry gates',()=>{
 const approved=mk('LEGACY-APPROVED',{days:22,approvedDays:1});
 assert.equal(ticketAdmission(approved,{now}).eligible,true);
 assert.equal(checkOwnerRunnerRequest(approved.job,{now}).eligible,true);
 assert.equal(checkOwnerRunnerRequest(approved.job,{now,deps:[{status:'blocked'}]}).reason,'dependency_pending');
 assert.equal(checkOwnerRunnerRequest(approved.job,{now,lease:{leaseUntil:now+10000}}).reason,'runner_lease_active');
 const oldApproval=mk('LEGACY-OLD-APPROVAL',{days:22,approvedDays:10});
 assert.equal(ticketAdmission(oldApproval,{now}).reason,'background_ticket_aged_out');
});
test('reader failures and retries do not rejuvenate the original ticket creation age',()=>{
 const stale=mk('OLD',{days:9,updatedDays:0,status:'working',summary:'Ready for a new read'});
 stale.job.progress.attemptedAt=new Date(now-500).toISOString();
 assert.equal(ticketAdmission(stale,{now}).reason,'background_ticket_aged_out');
 const source=JSON.stringify(stale);
 filterActiveTickets([stale],{now});
 assert.equal(JSON.stringify(stale),source);
});
test('genuine recent blocked source retry is not discarded unless it needs missing owner input',()=>{
 const buildFailure=mk('SOURCE',{days:1,status:'blocked',
  summary:'Repair attempts exhausted: build: Model attempted an edit outside pinned source windows'});
 assert.equal(ticketAdmission(buildFailure,{now}).eligible,true);
 assert.equal(checkOwnerRunnerRequest(buildFailure.job,{now}).eligible,true);
 const noSpecs=mk('NEEDS-SPECS',{days:1,status:'blocked',summary:'No usable function signatures, owner must supply exact schema'});
 assert.equal(ticketAdmission(noSpecs,{now}).reason,'actionable_specs_required');
});
test('maximum age and look-ahead are bounded; malformed or absent created_at does not guess a deletion',()=>{
 const candidates=Array.from({length:8},(_,i)=>mk('JOB-'+i));
 assert.equal(filterActiveTickets(candidates,{now,maxLookAhead:3}).examined,3);
 assert.equal(filterActiveTickets(candidates,{now,maxLookAhead:3}).allowed.length,3);
 const unknown=mk('UNKNOWN');delete unknown.ticket.created_at;
 assert.equal(ticketAdmission(unknown,{now}).eligible,true);
 assert.equal(ticketAdmission(mk('OLD',{days:20}),{now,maximumAgeDays:Infinity}).reason,'background_ticket_aged_out');
});

test('immutable source edit path is a technical evidence blocker, never an owner permission request or runnable job',()=>{
 const summary='Reader blocker: owner_input_required: The failure report does not specify which repository file triggered the “Edit must match immutable source exactly once” error. The exact path is required to locate the immutable-source violation.';
 const job=mk('IW-20261028-DD1151EC',{days:1,status:'blocked',summary,jobId:'TASK-2'});
 const snapshot=JSON.stringify(job);
 assert.deepEqual(ticketAdmission(job,{now}),{eligible:false,reason:'technical_source_evidence_required',selected:false});
 assert.equal(checkOwnerRunnerRequest(job.job,{now}).reason,'technical_source_evidence_required');
 assert.equal(ticketAdmission(job,{now,requested:{ticketId:job.ticket.id,jobId:'TASK-2'}}).eligible,false);
 assert.equal(JSON.stringify(job),snapshot,'diagnosis must not requeue or mutate blocked tickets');
 const genuine=mk('SECURE',{status:'blocked',summary:summary+' Owner approval required for wallet access.'});
 assert.equal(ticketAdmission(genuine,{now}).reason,'owner_decision_required');
 assert.equal(checkOwnerRunnerRequest(genuine.job,{now}).reason,'owner_decision_required');
});


test('signed owner selection includes only same-ticket same-repository prerequisite closure of aged work',()=>{
 const primary=mk('OLD',{days:30,jobId:'TASK-3'});
 const predecessor=mk('OLD',{days:30,jobId:'TASK-2'});
 const ancestor=mk('OLD',{days:30,jobId:'TASK-1'});
 const unrelated=mk('OLD',{days:30,jobId:'TASK-4'});
 const crossRepo=mk('OLD',{days:30,jobId:'TASK-5'});
 primary.job.dependencies=['TASK-2','TASK-5'];
 predecessor.job.dependencies=['TASK-1'];
 ancestor.job.dependencies=[];
 unrelated.job.dependencies=[];
 crossRepo.job.repository='www-infinity4/Other';
 const candidates=[primary,predecessor,ancestor,unrelated,crossRepo];
 const snapshot=JSON.stringify(candidates);
 const selected=filterActiveTickets(candidates,{now,requested:{ticketId:'OLD',jobId:'TASK-3'}});
 assert.deepEqual(selected.allowed.map(x=>x.job.id),['TASK-3','TASK-2','TASK-1']);
 assert.deepEqual(selected.deferred.map(x=>x.jobId),['TASK-4','TASK-5']);
 assert.equal(JSON.stringify(candidates),snapshot,'selection cannot modify D1 tickets or grant a lease');
});
test('security-held prerequisite stays deferred even when an owner selects its dependent',()=>{
 const primary=mk('OLD',{days:30,jobId:'TASK-2'});
 const restricted=mk('OLD',{days:30,jobId:'TASK-1',status:'blocked',blocker:'security_hold'});
 primary.job.dependencies=['TASK-1'];
 const selected=filterActiveTickets([primary,restricted],{now,requested:{ticketId:'OLD',jobId:'TASK-2'}});
 assert.deepEqual(selected.allowed.map(x=>x.job.id),['TASK-2']);
 assert.deepEqual(selected.deferred.map(x=>x.reason),['owner_decision_required']);
 assert.equal(checkOwnerRunnerRequest(primary.job,{now,deps:[restricted.job]}).reason,'dependency_pending');
});

test('selected old ticket and its prerequisites remain visible beyond the bounded candidate window',()=>{
 const unrelated=Array.from({length:500},(_,i)=>mk('OTHER-'+i,{days:0}));
 const primary=mk('SELECTED',{days:30,jobId:'TASK-3'});
 const predecessor=mk('SELECTED',{days:30,jobId:'TASK-2'});
 const ancestor=mk('SELECTED',{days:30,jobId:'TASK-1'});
 primary.job.dependencies=['TASK-2'];
 predecessor.job.dependencies=['TASK-1'];
 ancestor.job.dependencies=[];
 // The real claim sorts the selected stage first. Its old prerequisites
 // still fall behind 500 unrelated stages unless selection precedes the cap.
 const candidates=sortCandidates([...unrelated,primary,predecessor,ancestor],
  {ticketId:'SELECTED',jobId:'TASK-3'});
 const snapshot=JSON.stringify(candidates);
 const selected=filterActiveTickets(candidates,{now,
  requested:{ticketId:'SELECTED',jobId:'TASK-3'}});
 assert.equal(selected.examined,500,'retain the existing hard scan budget');
 assert.deepEqual(selected.allowed.filter(c=>c.ticket.id==='SELECTED').map(c=>c.job.id),
  ['TASK-3','TASK-2','TASK-1']);
 assert.equal(JSON.stringify(candidates),snapshot,'selection is not a ticket mutation');
 assert.equal(checkOwnerRunnerRequest(primary.job,{now,deps:[predecessor.job]}).reason,'dependency_pending');
 assert.equal(checkOwnerRunnerRequest(ancestor.job,{now,lease:{leaseUntil:now+1000}}).reason,'runner_lease_active');
 assert.equal(checkOwnerRunnerRequest(ancestor.job,{now,lease:{leaseUntil:now-1}}).eligible,true);
});

test('ticket-only owner selection is retained inside a full candidate window',()=>{
 const candidates=[...Array.from({length:500},(_,i)=>mk('OTHER-'+i,{days:0})),
  mk('SELECTED',{days:30})];
 const selected=filterActiveTickets(candidates,{now,requested:{ticketId:'SELECTED'}});
 assert.equal(selected.examined,500);
 assert.equal(selected.allowed[0].ticket.id,'SELECTED');
 assert.equal(selected.allowed.length,500);
});

test('selected prerequisite prioritization never admits security-held or cross-repository work',()=>{
 const primary=mk('SELECTED',{days:30,jobId:'TASK-3'});
 const secure=mk('SELECTED',{days:30,jobId:'TASK-2',status:'blocked',blocker:'security_hold'});
 const crossRepo=mk('SELECTED',{days:30,jobId:'TASK-1'});
 crossRepo.job.repository='www-infinity4/Moltnook';
 primary.job.dependencies=['TASK-2','TASK-1'];
 const unrelated=Array.from({length:500},(_,i)=>mk('OTHER-'+i,{days:0}));
 const selected=filterActiveTickets([primary,...unrelated,secure,crossRepo],{now,
  requested:{ticketId:'SELECTED',jobId:'TASK-3'}});
 assert.deepEqual(selected.allowed.filter(c=>c.ticket.id==='SELECTED').map(c=>c.job.id),['TASK-3']);
 assert.deepEqual(selected.deferred.filter(c=>c.ticketId==='SELECTED'),
  [{ticketId:'SELECTED',jobId:'TASK-2',reason:'owner_decision_required'}]);
 assert.equal(checkOwnerRunnerRequest(primary.job,{now,deps:[secure.job,crossRepo.job]}).reason,'dependency_pending');
});
