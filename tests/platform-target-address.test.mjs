import { test } from 'node:test';
import assert from 'node:assert/strict';
import { isStoreIpv4 } from '../server/store-setup.mjs';

test('seller provisioning rejects both central platform VPS addresses', () => {
  assert.equal(isStoreIpv4('43.173.1.205'), false);
  assert.equal(isStoreIpv4('43.173.41.24'), false);
  assert.equal(isStoreIpv4('8.8.4.4'), true);
});
