// firestore.rules against the emulator: releases are read-only, and each listener's lists are theirs alone.
// The architecture's main risk ("security rules leaking lists") is tested here with two accounts.
// Run from the repo root: cd rules-tests && npm run test:emulator

import { readFileSync } from 'node:fs';
import { after, before, beforeEach, describe, test } from 'node:test';

import { assertFails, assertSucceeds, initializeTestEnvironment } from '@firebase/rules-unit-testing';
import { doc, getDoc, getDocs, collection, serverTimestamp, setDoc, updateDoc, deleteDoc, writeBatch } from 'firebase/firestore';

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
    await setDoc(doc(db, 'artists/mira-sol'), { name: 'Mira Sol' });
    await setDoc(doc(db, 'users/alice/lists/road-trip'), { name: 'Road trip', nameKey: 'road trip', createdAt: new Date() });
    await setDoc(doc(db, 'users/alice/lists/road-trip/entries/neon-prayer'), { title: 'Neon Prayer', savedAt: new Date() });
  });
});

const alice = () => env.authenticatedContext('alice').firestore();
const bob = () => env.authenticatedContext('bob').firestore();
const nobody = () => env.unauthenticatedContext().firestore();

const newList = (name) => ({ name, nameKey: name.toLowerCase(), createdAt: serverTimestamp() });
const entry = () => ({ title: 'Neon Prayer', artist: 'Mira Sol', type: 'album', releaseDate: '2026-09-29',
  coverUrl: null, artistPhotoUrl: null, savedAt: serverTimestamp() });

describe('releases and artists', () => {
  test('need a signed-in listener to read', async () => {
    await assertFails(getDoc(doc(nobody(), 'releases/neon-prayer')));
    await assertFails(getDoc(doc(nobody(), 'artists/mira-sol')));
    await assertSucceeds(getDoc(doc(alice(), 'releases/neon-prayer')));
    await assertSucceeds(getDocs(collection(alice(), 'releases')));
    await assertSucceeds(getDoc(doc(alice(), 'artists/mira-sol')));
  });

  test('are written only by the import function', async () => {
    await assertFails(setDoc(doc(alice(), 'releases/fake'), { title: 'Fake' }));
    await assertFails(updateDoc(doc(alice(), 'releases/neon-prayer'), { title: 'Changed' }));
    await assertFails(deleteDoc(doc(alice(), 'artists/mira-sol')));
  });
});

describe("a listener's lists", () => {
  test('are readable only by their owner', async () => {
    await assertSucceeds(getDocs(collection(alice(), 'users/alice/lists')));
    await assertSucceeds(getDocs(collection(alice(), 'users/alice/lists/road-trip/entries')));
    await assertFails(getDocs(collection(bob(), 'users/alice/lists')));
    await assertFails(getDoc(doc(bob(), 'users/alice/lists/road-trip')));
    await assertFails(getDocs(collection(bob(), 'users/alice/lists/road-trip/entries')));
    await assertFails(getDocs(collection(nobody(), 'users/alice/lists')));
  });

  test("can't be changed by anyone else", async () => {
    await assertFails(setDoc(doc(bob(), 'users/alice/lists/sneaky'), newList('Sneaky')));
    await assertFails(updateDoc(doc(bob(), 'users/alice/lists/road-trip'), { name: 'Mine', nameKey: 'mine' }));
    await assertFails(deleteDoc(doc(bob(), 'users/alice/lists/road-trip')));
    await assertFails(setDoc(doc(bob(), 'users/alice/lists/road-trip/entries/neon-prayer'), entry()));
    await assertFails(deleteDoc(doc(bob(), 'users/alice/lists/road-trip/entries/neon-prayer')));
  });

  test('can be created, renamed and deleted by their owner', async () => {
    await assertSucceeds(setDoc(doc(bob(), 'users/bob/lists/gym'), newList('Gym')));
    await assertSucceeds(updateDoc(doc(alice(), 'users/alice/lists/road-trip'), { name: 'Long drive', nameKey: 'long drive' }));
    await assertSucceeds(deleteDoc(doc(alice(), 'users/alice/lists/road-trip')));
  });

  test('need a name of 1 to 60 characters, and nothing else', async () => {
    await assertFails(setDoc(doc(bob(), 'users/bob/lists/a'), newList('')));
    await assertFails(setDoc(doc(bob(), 'users/bob/lists/b'), newList('x'.repeat(61))));
    await assertSucceeds(setDoc(doc(bob(), 'users/bob/lists/c'), newList('x'.repeat(60))));
    await assertFails(setDoc(doc(bob(), 'users/bob/lists/d'), { ...newList('Gym'), nameKey: 'something else' }));
    await assertFails(setDoc(doc(bob(), 'users/bob/lists/e'), { ...newList('Gym'), public: true }));
    await assertFails(setDoc(doc(bob(), 'users/bob/lists/f'), { ...newList('Gym'), createdAt: new Date(2000, 0, 1) }));
    await assertFails(updateDoc(doc(alice(), 'users/alice/lists/road-trip'), { createdAt: new Date(2000, 0, 1) }));
  });
});

describe('saving a project to a list', () => {
  test('works for a release that exists, in a list that exists', async () => {
    const db = bob();
    await setDoc(doc(db, 'users/bob/lists/gym'), newList('Gym'));
    await assertSucceeds(setDoc(doc(db, 'users/bob/lists/gym/entries/neon-prayer'), entry()));
  });

  test('can make the list and its first entry in one batch', async () => {
    const db = bob();
    const batch = writeBatch(db);
    batch.set(doc(db, 'users/bob/lists/first'), newList('Friday picks'));
    batch.set(doc(db, 'users/bob/lists/first/entries/neon-prayer'), entry());
    await assertSucceeds(batch.commit());
  });

  test("is refused for a release that doesn't exist, or a list that doesn't", async () => {
    const db = bob();
    await setDoc(doc(db, 'users/bob/lists/gym'), newList('Gym'));
    await assertFails(setDoc(doc(db, 'users/bob/lists/gym/entries/made-up'), entry()));
    await assertFails(setDoc(doc(db, 'users/bob/lists/missing/entries/neon-prayer'), entry()));
  });

  test('saves a project once per list: a second save is not an update', async () => {
    await assertFails(setDoc(doc(alice(), 'users/alice/lists/road-trip/entries/neon-prayer'), entry()));
  });

  test('can be undone by the owner', async () => {
    await assertSucceeds(deleteDoc(doc(alice(), 'users/alice/lists/road-trip/entries/neon-prayer')));
  });

  test('only stores the fields the list page shows', async () => {
    const db = bob();
    await setDoc(doc(db, 'users/bob/lists/gym'), newList('Gym'));
    await assertFails(setDoc(doc(db, 'users/bob/lists/gym/entries/neon-prayer'), { ...entry(), rating: 5 }));
  });
});
