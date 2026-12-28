const { test } = require("node:test");
const assert = require("node:assert/strict");
const { roles, seedPatients } = require(`${process.env.NC_TEST_BUILD}/mocks/demo.js`);
const {
  eligibility,
  confirmFunds,
  emptyWorkflow,
  visiblePublications,
  publish,
  makeCredential,
  hashPassword,
} = require(`${process.env.NC_TEST_BUILD}/services/workflow.js`);
const {
  isStaffHashRoute,
  staffHashForView,
  staffViewFromHash,
} = require(`${process.env.NC_TEST_BUILD}/app/router/routes.js`);

const [admin, , reception, , doctor, nutrition, cashier] = roles;
const patient = seedPatients[3],
  id = patient.id;
const unpaid = {
  id: "HD1",
  patient: id,
  visit: "LH1",
  amounts: [450000],
  paid: false,
  day: "2026-04-01",
};
const verified = { ...emptyWorkflow, verified: [id] };
const active = {
  ...verified,
  accounts: {
    [id]: { patient: id, active: true, first: false, version: 1, hash: "hash" },
  },
};

test("Unpaid, recorded-only and unverified payments do not enable issuance", () => {
  assert.ok(eligibility(reception, verified, [unpaid], patient));
  assert.ok(
    eligibility(
      reception,
      verified,
      [{ ...unpaid, received: 450000 }],
      patient,
    ),
  );
  assert.ok(
    eligibility(
      reception,
      { ...emptyWorkflow, verified: [] },
      [{ ...unpaid, paid: true }],
      patient,
    ),
  );
  assert.ok(eligibility(admin, verified, [{ ...unpaid, paid: true }], patient));
});
test("Only cashier can confirm a sufficient verified amount; returning patient cannot be issued again", () => {
  const pending = { ...unpaid, received: 450000 };
  assert.throws(() => confirmFunds(reception, pending, 450000, "Lễ tân"));
  assert.throws(() =>
    confirmFunds(cashier, { ...unpaid, received: 100 }, 100, "Thu ngân"),
  );
  assert.throws(() => confirmFunds(cashier, pending, 400000, "Thu ngân"));
  assert.throws(() => confirmFunds(cashier, unpaid, 450000, "Thu ngân"));
  const paid = confirmFunds(cashier, pending, 450000, "Thu ngân");
  assert.equal(eligibility(reception, verified, [paid], patient), "");
  assert.ok(eligibility(cashier, active, [paid, unpaid], patient));
  assert.throws(() => confirmFunds(cashier, paid, 450000, "Thu ngân"));
});
test("Only explicitly published versions are visible, with patient, first-login and session guards", () => {
  const plan = {
    id: "DD1",
    patient: id,
    title: "Đã duyệt",
    note: "Phiên bản đã duyệt",
    status: 2,
    ai: true,
    foods: ["Mẫu"],
  };
  const payload = {
    id: plan.id,
    patient: id,
    kind: "roadmap",
    title: plan.title,
    text: plan.note,
    actor: "Chuyên gia",
    plan,
  };
  assert.equal(visiblePublications(active, id, 1).length, 0);
  assert.throws(() => publish(doctor, active, payload));
  assert.throws(() =>
    publish(nutrition, active, { ...payload, plan: { ...plan, status: 0 } }),
  );
  const first = publish(nutrition, active, payload);
  plan.foods[0] = "Thay đổi nội bộ";
  assert.equal(visiblePublications(first, id, 1)[0].plan.foods[0], "Mẫu");
  assert.equal(visiblePublications(first, id, 2).length, 0);
  assert.equal(visiblePublications(first, "BN0001", 1).length, 0);
  const firstLogin = {
    ...first,
    accounts: { [id]: { ...active.accounts[id], first: true } },
  };
  assert.equal(visiblePublications(firstLogin, id, 1).length, 0);
  const second = publish(nutrition, first, {
    ...payload,
    text: "Nội dung lần hai",
  });
  assert.equal(visiblePublications(second, id, 1).length, 1);
  assert.equal(visiblePublications(second, id, 1)[0].version, 2);
  assert.throws(() => publish(admin, active, { ...payload, kind: "history" }));
  assert.throws(() =>
    publish(doctor, active, { ...payload, kind: "reminder" }),
  );
});
test("Temporary credentials are random and represented by a scoped hash", async () => {
  const one = await makeCredential(id),
    two = await makeCredential(id);
  assert.notEqual(one.temporary, two.temporary);
  assert.notEqual(one.hash, one.temporary);
  assert.equal(one.hash, await hashPassword(id, one.temporary));
  assert.notEqual(one.hash, await hashPassword("BN9999", one.temporary));
});
test("Staff hash routes resolve views and reject unknown staff paths", () => {
  assert.equal(staffViewFromHash("#/staff/patients"), "Bệnh nhân");
  assert.equal(staffHashForView("Tổng quan"), "#/staff/dashboard");
  assert.equal(isStaffHashRoute("#/staff/unknown"), true);
  assert.equal(staffViewFromHash("#/staff/unknown"), null);
});
