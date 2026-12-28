import { getLlmStatus } from '../../../core/worker.js';

// BYOK: public status never advertises an owner/server key.
export async function onRequestGet({ env }) {
  return getLlmStatus(env);
}
