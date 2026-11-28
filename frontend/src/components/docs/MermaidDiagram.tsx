import React, { useEffect, useId, useState } from 'react';
import mermaid from 'mermaid';
import { AlertTriangle, ZoomIn, ZoomOut, RotateCcw } from 'lucide-react';
import { useTheme } from '../../context/ThemeContext';

interface MermaidDiagramProps {
  code: string;
}

export const MermaidDiagram: React.FC<MermaidDiagramProps> = ({ code }) => {
  const { theme } = useTheme();
  const uniqueId = useId().replace(/:/g, '_');
  const [svg, setSvg] = useState<string>('');
  const [error, setError] = useState<string | null>(null);
  const [zoom, setZoom] = useState<number>(1);

  useEffect(() => {
    let cancelled = false;

    const renderDiagram = async () => {
      try {
        mermaid.initialize({
          startOnLoad: false,
          securityLevel: 'strict',
          theme: theme === 'dark' ? 'dark' : 'default',
          flowchart: {
            useMaxWidth: true,
            htmlLabels: false,
            curve: 'basis',
          },
        });

        const renderId = `rampart_mermaid_${uniqueId}_${theme}`;
        const { svg: renderedSvg } = await mermaid.render(renderId, code.trim());
        if (!cancelled) {
          setSvg(renderedSvg);
          setError(null);
        }
      } catch (err: unknown) {
        if (!cancelled) {
          setSvg('');
          setError(err instanceof Error ? err.message : 'Invalid Mermaid diagram syntax.');
        }
      }
    };

    renderDiagram();
    return () => {
      cancelled = true;
    };
  }, [code, theme, uniqueId]);

  if (error) {
    return (
      <div
        data-testid="mermaid-error-fallback"
        className="my-5 rounded-lg border border-[#F2D79E] dark:border-[#4D3E25] bg-[#FCF7ED] dark:bg-[#2C2417] p-4 space-y-2"
      >
        <div className="flex items-center gap-2 text-xs font-semibold text-[#7D5715] dark:text-[#E6C078]">
          <AlertTriangle className="h-4 w-4 shrink-0" />
          <span>Unable to render Mermaid diagram: {error}</span>
        </div>
        <pre className="overflow-x-auto rounded bg-[#141821] text-[#E6EDF3] p-3 text-xs font-mono">
          {code}
        </pre>
      </div>
    );
  }

  return (
    <div
      data-testid="mermaid-diagram-container"
      className="my-5 rounded-xl border border-[#E5E5E5] dark:border-[#2B3241] bg-[#FAFAFA] dark:bg-[#141821] overflow-hidden"
    >
      {/* Diagram Toolbar */}
      <div className="flex items-center justify-between px-3.5 py-2 border-b border-[#E5E5E5] dark:border-[#2B3241] bg-white/70 dark:bg-[#191E29]/70 text-2xs font-mono text-[#777777] dark:text-[#A1A5B5]">
        <span>ARCHITECTURE DIAGRAM · MERMAID</span>
        <div className="flex items-center gap-1">
          <button
            type="button"
            onClick={() => setZoom((z) => Math.max(0.6, Number((z - 0.15).toFixed(2))))}
            className="p-1 rounded hover:bg-[#EFEFEF] dark:hover:bg-[#202635] transition-colors"
            title="Zoom out"
            aria-label="Zoom out diagram"
          >
            <ZoomOut className="h-3.5 w-3.5" />
          </button>
          <span className="px-1.5 min-w-[44px] text-center">{Math.round(zoom * 100)}%</span>
          <button
            type="button"
            onClick={() => setZoom((z) => Math.min(1.8, Number((z + 0.15).toFixed(2))))}
            className="p-1 rounded hover:bg-[#EFEFEF] dark:hover:bg-[#202635] transition-colors"
            title="Zoom in"
            aria-label="Zoom in diagram"
          >
            <ZoomIn className="h-3.5 w-3.5" />
          </button>
          <button
            type="button"
            onClick={() => setZoom(1)}
            className="p-1 rounded hover:bg-[#EFEFEF] dark:hover:bg-[#202635] transition-colors"
            title="Reset zoom"
            aria-label="Reset diagram zoom"
          >
            <RotateCcw className="h-3.5 w-3.5" />
          </button>
        </div>
      </div>

      {/* Scrollable Diagram Canvas */}
      <div className="p-4 overflow-x-auto max-w-full">
        {svg ? (
          <div
            className="flex justify-center transition-transform origin-top-left [&_svg]:max-w-full [&_svg]:h-auto"
            style={{ transform: `scale(${zoom})`, transformOrigin: 'top center' }}
            dangerouslySetInnerHTML={{ __html: svg }}
          />
        ) : (
          <div className="py-8 text-center text-xs font-mono text-[#888888] dark:text-[#777F90]">
            Rendering diagram...
          </div>
        )}
      </div>
    </div>
  );
};
