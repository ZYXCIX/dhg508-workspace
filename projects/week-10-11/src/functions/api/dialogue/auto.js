import { processDialogue, readJsonBody } from '../../../core/worker.js';

export async function onRequestPost({ request, env }) {
  const parsed = await readJsonBody(request);
  if (parsed.error) return parsed.error;
  const playerKey = request.headers.get('X-DeepSeek-Key') || '';
  return processDialogue('auto', parsed.body, env, playerKey);
}
