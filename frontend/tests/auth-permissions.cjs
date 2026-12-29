const { test } = require('node:test');
const assert = require('node:assert/strict');
const { can, administrationViews } = require(process.env.NC_TEST_BUILD + '/features/auth/permissions.js');

const identity = (roles, permissions, must_change_password = false) => ({
  id: 'synthetic', login_name: 'synthetic', roles, permissions, must_change_password,
});
test('Authentication and temporary password states deny administration navigation', () => {
  assert.equal(can(null, 'users.read'), false);
  assert.deepEqual(administrationViews(null), []);
  assert.deepEqual(administrationViews(identity(['admin'], ['users.read'], true)), []);
});
test('Customer is denied even if a permission is present in client state', () => {
  assert.equal(can(identity(['customer'], ['users.read']), 'users.read'), false);
  assert.deepEqual(administrationViews(identity(['customer'], ['staff.read', 'users.read'])), []);
});
test('Navigation follows server permissions, not role labels', () => {
  assert.deepEqual(administrationViews(identity(['admin'], [])), []);
  assert.deepEqual(administrationViews(identity(['manager'], ['staff.read', 'schedules.read'])), ['Nhân sự']);
  assert.deepEqual(administrationViews(identity(['doctor'], ['schedules.read', 'services.read'])), ['Nhân sự']);
});
test('Account navigation requires account or permission read grants', () => {
  assert.deepEqual(administrationViews(identity(['admin'], ['staff.read', 'users.read', 'roles.read'])), ['Nhân sự', 'Cài đặt']);
  assert.equal(can(identity(['manager'], ['staff.read']), 'users.create'), false);
});
