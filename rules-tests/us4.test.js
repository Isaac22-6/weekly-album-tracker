// US4 criterion 7, against the real firestore.rules: a signed-in listener can't save a project into a
// list that belongs to another account, and that list is left unchanged.
// Run from the repo root: cd rules-tests && npm run test:emulator

import { readFileSync } from 'node:fs';
import { after, before, beforeEach, describe, test } from 'node:test';
import assert from 'node:assert/strict';

import { assertFails, assertSucceeds, initializeTestEnvironment } from '@firebase/rules-unit-testing';
import { collection, doc, getDoc, getDocs, serverTimestamp, setDoc, writeBatch } from 'firebase/firestore';

let env;

before(async () => {
  env = await initializeTestEnvironment({
    projectId: 'demo-weekly-album-tracker',
    firestore: { rules: readFileSync(new URL('../firestore.rules', import.meta.url), 'utf8') },
  });
});

after(() => env.cleanup());

beforeEach(async () => {
  await env.clearFirestore();
  await env.withSecurityRulesDisabled(async (context) => {
    const db = context.firestore();
    await setDoc(doc(db, 'releases/neon-prayer'), { title: 'Neon Prayer', artist: 'Mira Sol', weekStart: '2026-09-27' });
    await setDoc(doc(db, 'users/alice/lists/friday-picks'), { name: 'Friday picks', nameKey: 'friday picks', createdAt: new Date() });
  });
});

const bob = () => env.authenticatedContext('bob').firestore();
const entry = () => ({ title: 'Neon Prayer', artist: 'Mira Sol', type: 'album', releaseDate: '2026-09-29',
  coverUrl: null, artistPhotoUrl: null, savedAt: serverTimestamp() });

describe('US4 criterion 7', () => {
  test("saving to another account's list is rejected and that list is unchanged", async () => {
    // Bob tries to add an entry to Alice's list, on its own and in a batch with a rename.
    await assertFails(setDoc(doc(bob(), 'users/alice/lists/friday-picks/entries/neon-prayer'), entry()));
    const db = bob();
    const batch = writeBatch(db);
    batch.update(doc(db, 'users/alice/lists/friday-picks'), { name: 'Hijacked', nameKey: 'hijacked' });
    batch.set(doc(db, 'users/alice/lists/friday-picks/entries/neon-prayer'), entry());
    await assertFails(batch.commit());

    // Bob can still save to a list of his own, so the refusal is about whose list it is.
    await assertSucceeds(setDoc(doc(bob(), 'users/bob/lists/mine'),
      { name: 'Mine', nameKey: 'mine', createdAt: serverTimestamp() }));
    await assertSucceeds(setDoc(doc(bob(), 'users/bob/lists/mine/entries/neon-prayer'), entry()));

    await env.withSecurityRulesDisabled(async (context) => {
      const db = context.firestore();
      const list = await getDoc(doc(db, 'users/alice/lists/friday-picks'));
      assert.equal(list.data().name, 'Friday picks');
      const entries = await getDocs(collection(db, 'users/alice/lists/friday-picks/entries'));
      assert.equal(entries.size, 0);
    });
  });
});
