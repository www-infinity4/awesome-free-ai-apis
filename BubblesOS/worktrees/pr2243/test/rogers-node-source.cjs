// Node's data URL loader cannot import Cloudflare's RPC runtime.
module.exports = function rogersNodeSource(source) {
 const rpcExport = 'export { BrainModels } from "./brain-models.js";';
 const rpcBase = 'import { WorkerEntrypoint } from "cloudflare:workers";';
 if (!source.includes(rpcExport) || !source.includes(rpcBase)) {
  throw Error('Rogers RPC exports changed. Check the Node fixture.');
 }
 return source.replace(rpcExport, '').replace(rpcBase,
  'class WorkerEntrypoint { constructor(env) { this.env = env; } }');
};
