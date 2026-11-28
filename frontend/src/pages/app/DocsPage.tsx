import React, { useEffect, useMemo, useRef, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import type { Components } from 'react-markdown';
import { BookOpen, ExternalLink, FileText } from 'lucide-react';
import { apiClient } from '../../api/client';
import {
  Button,
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
  ErrorBanner,
  LoadingState,
  PageHeader,
} from '../../components/ui';
import {
  resolveDocImageSrc,
  resolveDocLink,
  slugifyHeading,
} from '../../utils/docUtils';
import { MermaidDiagram } from '../../components/docs/MermaidDiagram';

interface DocEntry {
  doc_id: string;
  title: string;
  description: string;
  path: string;
}

interface DocContent extends DocEntry {
  content: string;
}

function extractTextContent(children: React.ReactNode): string {
  if (typeof children === 'string' || typeof children === 'number') {
    return String(children);
  }
  if (Array.isArray(children)) {
    return children.map(extractTextContent).join('');
  }
  if (React.isValidElement(children)) {
    return extractTextContent((children.props as { children?: React.ReactNode }).children);
  }
  return '';
}

export const DocsPage: React.FC = () => {
  const [searchParams, setSearchParams] = useSearchParams();
  const [docs, setDocs] = useState<DocEntry[]>([]);
  const [selectedId, setSelectedId] = useState<string>(
    searchParams.get('doc') || 'overview'
  );
  const [activeDoc, setActiveDoc] = useState<DocContent | null>(null);
  const [isLoading, setIsLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);
  const articleRef = useRef<HTMLDivElement>(null);

  const selectDoc = (docId: string) => {
    setSelectedId(docId);
    setSearchParams({ doc: docId });
    articleRef.current?.scrollIntoView?.({ behavior: 'smooth', block: 'start' });
  };

  useEffect(() => {
    const paramDoc = searchParams.get('doc');
    if (paramDoc && paramDoc !== selectedId) {
      setSelectedId(paramDoc);
    }
  }, [searchParams, selectedId]);

  useEffect(() => {
    let mounted = true;
    const loadCatalog = async () => {
      try {
        const list = await apiClient<DocEntry[]>('/api/v1/documentation');
        if (mounted) {
          setDocs(list);
          if (list.length > 0 && !list.some((d) => d.doc_id === selectedId)) {
            setSelectedId(list[0].doc_id);
          }
        }
      } catch (err: unknown) {
        if (mounted) {
          setError(err instanceof Error ? err.message : 'Failed to load RAMPART documentation catalog.');
        }
      }
    };
    loadCatalog();
    return () => {
      mounted = false;
    };
  }, []);

  useEffect(() => {
    let mounted = true;
    const loadDoc = async () => {
      setIsLoading(true);
      setError(null);
      try {
        const data = await apiClient<DocContent>(`/api/v1/documentation/${encodeURIComponent(selectedId)}`);
        if (mounted) {
          setActiveDoc(data);
        }
      } catch (err: unknown) {
        if (mounted) {
          setError(err instanceof Error ? err.message : 'Failed to load documentation guide.');
        }
      } finally {
        if (mounted) {
          setIsLoading(false);
        }
      }
    };
    if (selectedId) {
      loadDoc();
    }
    return () => {
      mounted = false;
    };
  }, [selectedId]);

  const currentDocPath = activeDoc?.path || 'README.md';

  const markdownComponents = useMemo<Components>(
    () => ({
      h1: ({ children }) => {
        const id = slugifyHeading(extractTextContent(children));
        return (
          <h1
            id={id}
            className="text-2xl sm:text-3xl font-bold tracking-tight text-[#1F1F1F] dark:text-[#ECECF4] pb-3 mb-5 border-b border-[#E5E5E5] dark:border-[#2B3241] mt-2 first:mt-0"
          >
            {children}
          </h1>
        );
      },
      h2: ({ children }) => {
        const id = slugifyHeading(extractTextContent(children));
        return (
          <h2
            id={id}
            className="text-xl font-semibold tracking-tight text-[#1F1F1F] dark:text-[#ECECF4] pb-2 mt-8 mb-4 border-b border-[#EFEFEF] dark:border-[#252C3A]"
          >
            {children}
          </h2>
        );
      },
      h3: ({ children }) => {
        const id = slugifyHeading(extractTextContent(children));
        return (
          <h3
            id={id}
            className="text-base sm:text-lg font-semibold text-[#1F1F1F] dark:text-[#ECECF4] mt-6 mb-2.5"
          >
            {children}
          </h3>
        );
      },
      h4: ({ children }) => {
        const id = slugifyHeading(extractTextContent(children));
        return (
          <h4 id={id} className="text-sm font-semibold text-[#1F1F1F] dark:text-[#ECECF4] mt-5 mb-2">
            {children}
          </h4>
        );
      },
      h5: ({ children }) => (
        <h5 className="text-xs font-semibold uppercase tracking-wider text-[#555555] dark:text-[#A1A5B5] mt-4 mb-1.5">
          {children}
        </h5>
      ),
      h6: ({ children }) => (
        <h6 className="text-xs font-medium text-[#777777] dark:text-[#8E96A8] mt-4 mb-1.5">
          {children}
        </h6>
      ),
      p: ({ children }) => (
        <p className="text-sm leading-7 text-[#2D2D2D] dark:text-[#D5DBE7] my-3.5">
          {children}
        </p>
      ),
      strong: ({ children }) => (
        <strong className="font-semibold text-[#111111] dark:text-white">{children}</strong>
      ),
      em: ({ children }) => <em className="italic">{children}</em>,
      hr: () => <hr className="my-7 border-t border-[#E5E5E5] dark:border-[#2B3241]" />,
      blockquote: ({ children }) => (
        <blockquote className="my-4 border-l-4 border-[#0D5C63] dark:border-[#148A96] bg-[#F7FAFA] dark:bg-[#172128] px-4 py-2.5 rounded-r-lg text-sm text-[#334155] dark:text-[#CBD5E1] [&>p]:my-1">
          {children}
        </blockquote>
      ),
      ul: ({ children }) => (
        <ul className="my-3 ml-5 list-disc space-y-1.5 text-sm leading-6 text-[#2D2D2D] dark:text-[#D5DBE7] [&_ul]:my-1.5 [&_ul]:list-[circle]">
          {children}
        </ul>
      ),
      ol: ({ children }) => (
        <ol className="my-3 ml-5 list-decimal space-y-1.5 text-sm leading-6 text-[#2D2D2D] dark:text-[#D5DBE7] [&_ol]:my-1.5">
          {children}
        </ol>
      ),
      li: ({ children }) => <li className="pl-1">{children}</li>,
      table: ({ children }) => (
        <div className="my-5 overflow-x-auto rounded-lg border border-[#E5E5E5] dark:border-[#2B3241]">
          <table className="min-w-full divide-y divide-[#E5E5E5] dark:divide-[#2B3241] text-xs sm:text-sm">
            {children}
          </table>
        </div>
      ),
      thead: ({ children }) => (
        <thead className="bg-[#F8F9FA] dark:bg-[#191E29] text-left font-semibold text-[#1F1F1F] dark:text-[#ECECF4]">
          {children}
        </thead>
      ),
      tbody: ({ children }) => (
        <tbody className="divide-y divide-[#E5E5E5] dark:divide-[#2B3241] bg-white dark:bg-[#141821]">
          {children}
        </tbody>
      ),
      tr: ({ children }) => <tr className="hover:bg-[#FAFAFA] dark:hover:bg-[#1A202C]">{children}</tr>,
      th: ({ children }) => (
        <th className="px-3.5 py-2.5 text-xs font-semibold uppercase tracking-wider text-[#555555] dark:text-[#A1A5B5]">
          {children}
        </th>
      ),
      td: ({ children }) => (
        <td className="px-3.5 py-2.5 text-xs sm:text-sm text-[#2D2D2D] dark:text-[#D5DBE7] align-top">
          {children}
        </td>
      ),
      pre: ({ children }) => {
        if (React.isValidElement(children)) {
          const childProps = children.props as { className?: string; children?: React.ReactNode };
          if (childProps.className && /language-mermaid\b/.test(childProps.className)) {
            return <MermaidDiagram code={String(childProps.children || '').replace(/\n$/, '')} />;
          }
        }
        return (
          <pre className="my-4 overflow-x-auto rounded-lg border border-[#E5E5E5] dark:border-[#2B3241] bg-[#141821] text-[#E6EDF3] p-4 text-xs font-mono leading-relaxed">
            {children}
          </pre>
        );
      },
      code: ({ className, children }) => {
        const match = /language-(\w+)/.exec(className || '');
        const isBlock = Boolean(match) || String(children).includes('\n');
        if (isBlock) {
          return (
            <code className={`font-mono text-xs text-[#E6EDF3] ${className || ''}`}>
              {match && (
                <span className="block text-3xs uppercase tracking-wider text-[#7D8590] mb-2 select-none">
                  {match[1]}
                </span>
              )}
              {children}
            </code>
          );
        }
        return (
          <code className="rounded px-1.5 py-0.5 text-xs font-mono bg-[#F2F4F7] dark:bg-[#202635] text-[#0D5C63] dark:text-[#66C2DF] border border-[#E5E5E5] dark:border-[#2B3241]">
            {children}
          </code>
        );
      },
      img: ({ src, alt }) => {
        const resolved = resolveDocImageSrc(src);
        return (
          <figure className="my-5">
            <img
              src={resolved}
              alt={alt || 'RAMPART documentation screenshot'}
              className="rounded-lg border border-[#E5E5E5] dark:border-[#2B3241] shadow-sm max-w-full h-auto"
              loading="lazy"
            />
            {alt && (
              <figcaption className="mt-1.5 text-2xs text-[#777777] dark:text-[#8E96A8] font-mono">
                {alt}
              </figcaption>
            )}
          </figure>
        );
      },
      a: ({ href, children }) => {
        const resolved = resolveDocLink(href, currentDocPath);
        if (resolved.kind === 'doc') {
          return (
            <button
              type="button"
              onClick={() => selectDoc(resolved.docId)}
              className="text-[#0D5C63] dark:text-[#38B6FF] hover:underline font-medium inline"
            >
              {children}
            </button>
          );
        }
        if (resolved.kind === 'anchor') {
          return (
            <a
              href={`#${resolved.id}`}
              onClick={(e) => {
                e.preventDefault();
                document.getElementById(resolved.id)?.scrollIntoView?.({ behavior: 'smooth' });
              }}
              className="text-[#0D5C63] dark:text-[#38B6FF] hover:underline font-medium"
            >
              {children}
            </a>
          );
        }
        if (resolved.kind === 'external') {
          return (
            <a
              href={resolved.href}
              target="_blank"
              rel="noopener noreferrer"
              className="text-[#0D5C63] dark:text-[#38B6FF] hover:underline font-medium inline-flex items-center gap-0.5"
            >
              {children}
              <ExternalLink className="h-3 w-3 inline shrink-0" />
            </a>
          );
        }
        return (
          <span className="font-mono text-xs text-[#555555] dark:text-[#A1A5B5] underline decoration-dotted">
            {children}
          </span>
        );
      },
    }),
    [currentDocPath]
  );

  return (
    <div className="space-y-6" ref={articleRef}>
      <PageHeader
        title="RAMPART Documentation"
        description="Official operator guides, architecture documentation, Demo Mode instructions, and Judge Walkthrough."
        breadcrumbs={[{ label: 'Console', href: '/app' }, { label: 'Documentation' }]}
        actions={
          <a href="/api/v1/docs" target="_blank" rel="noopener noreferrer">
            <Button size="sm" variant="outline" leftIcon={<ExternalLink className="h-3.5 w-3.5" />}>
              OpenAPI Reference
            </Button>
          </a>
        }
      />

      {error && <ErrorBanner title="Documentation Error" message={error} />}

      <div className="grid grid-cols-1 lg:grid-cols-4 gap-6">
        {/* Guide Selector */}
        <Card className="border-[#E5E5E5] dark:border-[#2B3241] lg:col-span-1 h-fit lg:sticky lg:top-20">
          <CardHeader className="pb-3 border-b border-[#E5E5E5] dark:border-[#2B3241]">
            <CardTitle className="text-sm flex items-center gap-2">
              <BookOpen className="h-4 w-4 text-[#0D5C63] dark:text-[#148A96]" />
              Guides
            </CardTitle>
            <CardDescription className="text-2xs">Select a RAMPART document</CardDescription>
          </CardHeader>
          <CardContent className="p-2 space-y-1">
            {docs.map((doc) => {
              const isSelected = doc.doc_id === selectedId;
              return (
                <button
                  key={doc.doc_id}
                  type="button"
                  onClick={() => selectDoc(doc.doc_id)}
                  className={`w-full text-left px-3 py-2.5 rounded-lg transition-colors ${
                    isSelected
                      ? 'bg-[#0D5C63]/10 dark:bg-[#148A96]/15 text-[#0D5C63] dark:text-[#38B6FF] font-semibold'
                      : 'text-[#555555] dark:text-[#A1A5B5] hover:bg-[#F4F4F4] dark:hover:bg-[#202635]'
                  }`}
                >
                  <div className="text-xs flex items-center gap-2">
                    <FileText className="h-3.5 w-3.5 shrink-0" />
                    <span className="truncate">{doc.title}</span>
                  </div>
                  <div className="text-3xs font-mono text-[#888888] dark:text-[#777F90] mt-0.5 pl-5 truncate">
                    {doc.path}
                  </div>
                </button>
              );
            })}
          </CardContent>
        </Card>

        {/* Document Viewer */}
        <Card className="border-[#E5E5E5] dark:border-[#2B3241] lg:col-span-3">
          <CardHeader className="border-b border-[#E5E5E5] dark:border-[#2B3241]">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div>
                <CardTitle className="text-base">
                  {activeDoc ? activeDoc.title : 'Loading...'}
                </CardTitle>
                {activeDoc && (
                  <CardDescription className="text-xs mt-0.5">
                    {activeDoc.description} · <code className="font-mono text-2xs">{activeDoc.path}</code>
                  </CardDescription>
                )}
              </div>
            </div>
          </CardHeader>
          <CardContent className="p-6 sm:p-8">
            {isLoading ? (
              <LoadingState message="Loading RAMPART documentation..." />
            ) : activeDoc ? (
              <article className="max-w-4xl">
                <ReactMarkdown remarkPlugins={[remarkGfm]} components={markdownComponents}>
                  {activeDoc.content}
                </ReactMarkdown>
              </article>
            ) : null}
          </CardContent>
        </Card>
      </div>
    </div>
  );
};
