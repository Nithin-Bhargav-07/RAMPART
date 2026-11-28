export type ResolvedDocLink =
  | { kind: 'doc'; docId: string; anchor?: string }
  | { kind: 'external'; href: string }
  | { kind: 'anchor'; id: string }
  | { kind: 'repo'; path: string };

const DOC_PATH_TO_ID: Record<string, string> = {
  'readme.md': 'overview',
  'docs/user-guide.md': 'user-guide',
  'user-guide.md': 'user-guide',
  'docs/demo-mode.md': 'demo-mode',
  'demo-mode.md': 'demo-mode',
  'docs/architecture.md': 'architecture',
  'architecture.md': 'architecture',
  'docs/getting-started.md': 'getting-started',
  'getting-started.md': 'getting-started',
  'judge_walkthrough.md': 'judge-walkthrough',
  'docs/agent-skill.md': 'agent-skill',
  'agent-skill.md': 'agent-skill',
};

export function resolveDocLink(href: string | undefined, currentDocPath: string): ResolvedDocLink {
  if (!href) {
    return { kind: 'repo', path: '' };
  }

  const trimmed = href.trim();
  if (/^https?:\/\//i.test(trimmed)) {
    return { kind: 'external', href: trimmed };
  }

  if (trimmed.startsWith('#')) {
    return { kind: 'anchor', id: trimmed.slice(1) };
  }

  const [rawPath, anchor] = trimmed.split('#');
  const cleaned = rawPath.replace(/^\.\//, '').replace(/^(\.\.\/)+/, '').toLowerCase();

  if (DOC_PATH_TO_ID[cleaned]) {
    return { kind: 'doc', docId: DOC_PATH_TO_ID[cleaned], anchor };
  }

  // Handle relative links from inside docs/ (e.g., "architecture.md" when in "docs/user-guide.md")
  if (currentDocPath.startsWith('docs/')) {
    const inDocs = `docs/${cleaned}`;
    if (DOC_PATH_TO_ID[inDocs]) {
      return { kind: 'doc', docId: DOC_PATH_TO_ID[inDocs], anchor };
    }
  }

  return { kind: 'repo', path: rawPath };
}

export function resolveDocImageSrc(src: string | undefined): string {
  if (!src) return '';
  const trimmed = src.trim();
  if (/^https?:\/\//i.test(trimmed) || trimmed.startsWith('/api/')) {
    return trimmed;
  }

  // Match docs/screenshots/<file> or screenshots/<file>
  const match = trimmed.match(/(?:^|\/)(?:docs\/)?screenshots\/([^/?#]+)$/);
  if (match && match[1]) {
    return `/api/v1/documentation/assets/${encodeURIComponent(match[1])}`;
  }

  return trimmed;
}

export function slugifyHeading(text: string): string {
  return text
    .toLowerCase()
    .trim()
    .replace(/[^\w\s-]/g, '')
    .replace(/\s+/g, '-');
}
