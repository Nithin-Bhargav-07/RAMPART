import React from 'react';
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, waitFor, fireEvent } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { ThemeProvider } from '../../context/ThemeContext';
import { DocsPage } from './DocsPage';

vi.mock('mermaid', () => ({
  default: {
    initialize: vi.fn(),
    render: vi.fn(async (_id: string, code: string) => {
      if (code.includes('INVALID_SYNTAX')) {
        throw new Error('Parse error on line 1');
      }
      return { svg: '<svg data-testid="rendered-mermaid-svg"><text>Flowchart</text></svg>' };
    }),
  },
}));

const mockCatalog = [
  { doc_id: 'overview', title: 'Overview', description: 'Main README', path: 'README.md' },
  { doc_id: 'architecture', title: 'Architecture', description: 'Arch doc', path: 'docs/architecture.md' },
];

const mockReadmeContent = `# RAMPART

**Risk-Aware Monitoring** with *italic* text.

---

- Item one
  - Nested item

| Column A | Column B |
| :--- | :--- |
| Value 1 | Value 2 |

\`\`\`bash
uvicorn app.main:app --port 8000
\`\`\`

![Dashboard](docs/screenshots/dashboard-final.png)

See [Architecture](docs/architecture.md) or [Flagsmith](https://flagsmith.com/).

<script>window.__xss = true;</script>
`;

describe('DocsPage Markdown rendering', () => {
  beforeEach(() => {
    vi.restoreAllMocks();
  });

  it('renders headings, bold, lists, tables, code blocks, images, and safe links without raw markdown or XSS', async () => {
    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
      const url = typeof input === 'string' ? input : input.toString();
      if (url.endsWith('/api/v1/documentation')) {
        return new Response(JSON.stringify(mockCatalog), { status: 200 });
      }
      if (url.endsWith('/api/v1/documentation/overview')) {
        return new Response(
          JSON.stringify({ ...mockCatalog[0], content: mockReadmeContent }),
          { status: 200 }
        );
      }
      if (url.endsWith('/api/v1/documentation/architecture')) {
        return new Response(
          JSON.stringify({
            ...mockCatalog[1],
            content: '# Architecture\n\n```mermaid\nflowchart LR\n  A --> B\n```\n\n```mermaid\nINVALID_SYNTAX\n```\n\n```python\nprint("kept as code")\n```',
          }),
          { status: 200 }
        );
      }
      return new Response('Not found', { status: 404 });
    });

    const { container } = render(
      <ThemeProvider>
        <MemoryRouter initialEntries={['/app/docs']}>
          <DocsPage />
        </MemoryRouter>
      </ThemeProvider>
    );

    const h1 = await screen.findByRole('heading', { level: 1, name: 'RAMPART' });
    expect(h1).toBeInTheDocument();
    expect(screen.getByText('Risk-Aware Monitoring').tagName).toBe('STRONG');
    expect(screen.getByText('Column A').tagName).toBe('TH');
    expect(screen.getByText('Value 1').tagName).toBe('TD');
    expect(screen.getByText(/uvicorn app\.main:app/)).toBeInTheDocument();

    const img = screen.getByRole('img', { name: 'Dashboard' }) as HTMLImageElement;
    expect(img.getAttribute('src')).toBe('/api/v1/documentation/assets/dashboard-final.png');

    // XSS check: raw <script> tag must not be rendered into DOM
    expect(container.querySelector('script')).toBeNull();

    // Internal doc link navigation
    const archBtn = screen.getByRole('button', { name: 'Architecture' });
    fireEvent.click(archBtn);
    await waitFor(() => {
      expect(screen.getByRole('heading', { level: 1, name: 'Architecture' })).toBeInTheDocument();
    });

    // Mermaid diagram renders as SVG container, invalid syntax shows fallback, normal python block stays code
    await waitFor(() => {
      expect(screen.getByTestId('mermaid-diagram-container')).toBeInTheDocument();
      expect(screen.getByTestId('rendered-mermaid-svg')).toBeInTheDocument();
      expect(screen.getByTestId('mermaid-error-fallback')).toBeInTheDocument();
    });
    expect(screen.getByText(/print\("kept as code"\)/)).toBeInTheDocument();
  });
});
