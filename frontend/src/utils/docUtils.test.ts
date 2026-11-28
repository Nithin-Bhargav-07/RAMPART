import { describe, it } from 'node:test';
import assert from 'node:assert/strict';
import { resolveDocImageSrc, resolveDocLink, slugifyHeading } from './docUtils.ts';

describe('docUtils', () => {
  it('resolveDocLink maps internal markdown links across root and docs/ paths', () => {
    assert.deepEqual(resolveDocLink('docs/architecture.md', 'README.md'), {
      kind: 'doc',
      docId: 'architecture',
      anchor: undefined,
    });
    assert.deepEqual(resolveDocLink('getting-started.md#6-running-tests', 'docs/user-guide.md'), {
      kind: 'doc',
      docId: 'getting-started',
      anchor: '6-running-tests',
    });
    assert.deepEqual(resolveDocLink('../JUDGE_WALKTHROUGH.md', 'docs/demo-mode.md'), {
      kind: 'doc',
      docId: 'judge-walkthrough',
      anchor: undefined,
    });
    assert.deepEqual(resolveDocLink('docs/agent-skill.md', 'README.md'), {
      kind: 'doc',
      docId: 'agent-skill',
      anchor: undefined,
    });
    assert.deepEqual(resolveDocLink('https://flagsmith.com/', 'README.md'), {
      kind: 'external',
      href: 'https://flagsmith.com/',
    });
    assert.deepEqual(resolveDocLink('#core-capabilities', 'README.md'), {
      kind: 'anchor',
      id: 'core-capabilities',
    });
  });

  it('resolveDocImageSrc rewrites screenshot paths to backend asset endpoint', () => {
    assert.equal(
      resolveDocImageSrc('docs/screenshots/dashboard-final.png'),
      '/api/v1/documentation/assets/dashboard-final.png'
    );
    assert.equal(
      resolveDocImageSrc('screenshots/gate.png'),
      '/api/v1/documentation/assets/gate.png'
    );
  });

  it('slugifyHeading creates clean anchor slugs', () => {
    assert.equal(slugifyHeading('1. Opening Introduction (30 seconds)'), '1-opening-introduction-30-seconds');
  });
});
