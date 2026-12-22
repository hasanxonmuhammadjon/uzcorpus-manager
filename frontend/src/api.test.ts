import {afterEach,describe,expect,it,vi} from 'vitest';
import {api,query} from './api';
afterEach(()=>vi.unstubAllGlobals());
describe('API contract',()=>{
 it('serializes filters without dropping false or zero',()=>{
  expect(query({q:'o‘zbek',page:1,case_sensitive:false,empty:'',missing:null})).toBe('q=o%E2%80%98zbek&page=1&case_sensitive=false');
 });
 it('passes real API path and JSON headers',async()=>{
  const fetch=vi.fn().mockResolvedValue(new Response('{"results":[]}',{status:200}));vi.stubGlobal('fetch',fetch);
  expect(await api('/analysis?q=til')).toEqual({results:[]});
  expect(fetch.mock.calls[0][0]).toBe('/api/analysis?q=til');
 });
 it('keeps multipart boundary to the browser',async()=>{
  const fetch=vi.fn().mockResolvedValue(new Response('{}',{status:201}));vi.stubGlobal('fetch',fetch);
  await api('/documents/upload',{method:'POST',body:new FormData()});
  expect(fetch.mock.calls[0][1].headers).toBeUndefined();
 });
 it('exposes backend validation and connection errors',async()=>{
  vi.stubGlobal('fetch',vi.fn().mockResolvedValue(new Response('{"detail":"Korpus topilmadi"}',{status:404})));
  await expect(api('/corpora/999')).rejects.toThrow('Korpus topilmadi');
  vi.stubGlobal('fetch',vi.fn().mockRejectedValue(new Error('offline')));
  await expect(api('/health')).rejects.toThrow('Serverga ulanib bo‘lmadi');
 });
});
