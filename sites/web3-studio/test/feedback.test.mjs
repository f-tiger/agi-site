import test from 'node:test';
import assert from 'node:assert/strict';
import { createFeedbackIdStore } from '../public/feedback.mjs';

test('reuses the same feedback id across retries for identical choices', () => {
  let seq = 0;
  const store = createFeedbackIdStore(() => `id-${++seq}`);
  const fields = { frequency: 'weekly', usefulness: 'high', interest: 'yes', ownCompleted: true };
  const first = store.idFor(fields);
  const retry = store.idFor({ ...fields });
  assert.equal(first, 'id-1');
  assert.equal(retry, 'id-1');
});

test('generates a new feedback id after clear or when choices change', () => {
  let seq = 0;
  const store = createFeedbackIdStore(() => `id-${++seq}`);
  const a = store.idFor({ frequency: 'weekly', usefulness: 'high', interest: 'yes', ownCompleted: false });
  const b = store.idFor({ frequency: 'daily', usefulness: 'high', interest: 'yes', ownCompleted: false });
  assert.equal(a, 'id-1');
  assert.equal(b, 'id-2');
  store.clear();
  const c = store.idFor({ frequency: 'daily', usefulness: 'high', interest: 'yes', ownCompleted: false });
  assert.equal(c, 'id-3');
});
