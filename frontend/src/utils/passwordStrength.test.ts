import test from 'node:test';
import assert from 'node:assert/strict';
import { evaluatePasswordStrength } from './passwordStrength.ts';

test('Password strength: empty password returns score 0 and initial prompt', () => {
  const result = evaluatePasswordStrength('');
  assert.equal(result.score, 0);
  assert.equal(result.label, '—');
});

test('Password strength: under 8 characters is classified as Weak', () => {
  const r1 = evaluatePasswordStrength('short');
  assert.equal(r1.level, 'weak');
  assert.equal(r1.score, 1);
  assert.equal(r1.label, 'Weak');
  assert.match(r1.feedback, /8 characters/);

  const r2 = evaluatePasswordStrength('A1!b');
  assert.equal(r2.level, 'weak');
  assert.equal(r2.score, 1);
});

test('Password strength: common patterns and dictionary words are classified as Weak', () => {
  const r1 = evaluatePasswordStrength('password123');
  assert.equal(r1.level, 'weak');
  assert.equal(r1.score, 1);
  assert.match(r1.feedback, /common words/i);

  const r2 = evaluatePasswordStrength('adminPass2026!');
  assert.equal(r2.level, 'weak');
  assert.equal(r2.score, 1);
  assert.match(r2.feedback, /common words/i);

  const r3 = evaluatePasswordStrength('qwertyuiop123');
  assert.equal(r3.level, 'weak');
  assert.equal(r3.score, 1);
});

test('Password strength: username match is classified as Weak', () => {
  const r1 = evaluatePasswordStrength('superSecretNithin123!', 'nithin');
  assert.equal(r1.level, 'weak');
  assert.equal(r1.score, 1);
  assert.match(r1.feedback, /username/i);
});

test('Password strength: sequential characters and keyboard sequences are classified as Weak', () => {
  const r1 = evaluatePasswordStrength('Tuvw98765');
  assert.equal(r1.level, 'weak');
  assert.equal(r1.score, 1);
  assert.match(r1.feedback, /sequential/i);

  const r2 = evaluatePasswordStrength('Qwerty129');
  assert.equal(r2.level, 'weak');
  assert.equal(r2.score, 1);
  assert.match(r2.feedback, /sequential|common words/i);
});

test('Password strength: repeated characters are flagged', () => {
  const r1 = evaluatePasswordStrength('aaaa1111');
  assert.equal(r1.level, 'weak');
  assert.equal(r1.score, 1);
});

test('Password strength: Fair classification for moderate passwords', () => {
  const r = evaluatePasswordStrength('blueberry987'); // len 12, lower + digits = 2 variety
  assert.equal(r.level, 'fair');
  assert.equal(r.score, 2);
  assert.equal(r.label, 'Fair');
});

test('Password strength: Good classification for diverse or long passwords', () => {
  const r = evaluatePasswordStrength('Blueberry9'); // len 10, 3 variety -> Good
  assert.equal(r.level, 'good');
  assert.equal(r.score, 3);
  assert.equal(r.label, 'Good');
});

test('Password strength: Strong classification for resilient passwords', () => {
  const r1 = evaluatePasswordStrength('Blueberry!987'); // len 13, lower + upper + digit + symbol = 4 variety, len >= 10 -> Strong
  assert.equal(r1.level, 'strong');
  assert.equal(r1.score, 4);
  assert.equal(r1.label, 'Strong');

  const r2 = evaluatePasswordStrength('CorrectHorse-Battery99!');
  assert.equal(r2.level, 'strong');
  assert.equal(r2.score, 4);
});
