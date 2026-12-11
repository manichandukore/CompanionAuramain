import React from 'react';

interface AuraMessageTextProps {
  content: string;
  isUser?: boolean;
}

function renderInline(text: string, isUser: boolean): React.ReactNode[] {
  const parts: React.ReactNode[] = [];
  // Match **bold**, *italic*, or `code`
  const tokenRegex = /(\*\*[^*]+\*\*|\*[^*]+\*|`[^`]+`)/g;
  let lastIndex = 0;
  let match: RegExpExecArray | null;
  let keyIdx = 0;

  while ((match = tokenRegex.exec(text)) !== null) {
    if (match.index > lastIndex) {
      parts.push(text.slice(lastIndex, match.index));
    }
    const token = match[0];
    if (token.startsWith('**') && token.endsWith('**')) {
      parts.push(
        <strong key={`b_${keyIdx++}`} className="font-bold">
          {token.slice(2, -2)}
        </strong>
      );
    } else if (token.startsWith('*') && token.endsWith('*')) {
      parts.push(
        <em key={`i_${keyIdx++}`} className="italic opacity-95">
          {token.slice(1, -1)}
        </em>
      );
    } else if (token.startsWith('`') && token.endsWith('`')) {
      const codeVal = token.slice(1, -1);
      const isPhoneNumber = /^[0-9+\s/()-]{3,20}$/.test(codeVal.trim()) && /\d{3}/.test(codeVal);
      if (isPhoneNumber && !isUser) {
        const dialTarget = codeVal.split('/')[0].replace(/[^\d+]/g, '');
        parts.push(
          <a
            key={`c_${keyIdx++}`}
            href={`tel:${dialTarget}`}
            className="inline-flex items-center px-1.5 py-0.5 mx-0.5 rounded bg-red-100 hover:bg-red-200 text-red-800 font-bold text-[12px] border border-red-200 underline decoration-red-400"
            title={`Call ${dialTarget}`}
          >
            {codeVal}
          </a>
        );
      } else {
        parts.push(
          <code
            key={`c_${keyIdx++}`}
            className={`px-1.5 py-0.5 mx-0.5 rounded font-mono text-[12px] ${
              isUser
                ? 'bg-white/20 text-white'
                : 'bg-slate-100 text-slate-800 border border-slate-200/80'
            }`}
          >
            {codeVal}
          </code>
        );
      }
    }
    lastIndex = match.index + token.length;
  }

  if (lastIndex < text.length) {
    parts.push(text.slice(lastIndex));
  }

  return parts.length > 0 ? parts : [text];
}

export const AuraMessageText: React.FC<AuraMessageTextProps> = ({ content, isUser = false }) => {
  if (!content) return null;

  const blocks = content.split(/\n{2,}/);

  return (
    <div className="space-y-2 leading-relaxed break-words">
      {blocks.map((block, bIdx) => {
        const lines = block.split('\n').filter((l) => l.trim().length > 0);
        if (lines.length === 0) return null;

        const isBulletBlock = lines.every((l) => /^\s*([-*•])\s+/.test(l));
        const isNumberedBlock = lines.every((l) => /^\s*\d+\.\s+/.test(l));

        if (isBulletBlock) {
          return (
            <ul key={bIdx} className="list-disc pl-5 space-y-1">
              {lines.map((line, lIdx) => (
                <li key={lIdx}>{renderInline(line.replace(/^\s*([-*•])\s+/, ''), isUser)}</li>
              ))}
            </ul>
          );
        }

        if (isNumberedBlock) {
          return (
            <ol key={bIdx} className="list-decimal pl-5 space-y-1">
              {lines.map((line, lIdx) => (
                <li key={lIdx}>{renderInline(line.replace(/^\s*\d+\.\s+/, ''), isUser)}</li>
              ))}
            </ol>
          );
        }

        // Mixed block: render line by line cleanly supporting mixed headings + list lines
        return (
          <div key={bIdx} className="space-y-1">
            {lines.map((line, lIdx) => {
              if (/^\s*([-*•])\s+/.test(line)) {
                return (
                  <div key={lIdx} className="flex items-start gap-2 pl-1.5">
                    <span className="mt-1.5 w-1.5 h-1.5 rounded-full bg-current opacity-60 shrink-0" />
                    <span>{renderInline(line.replace(/^\s*([-*•])\s+/, ''), isUser)}</span>
                  </div>
                );
              }
              return <p key={lIdx}>{renderInline(line, isUser)}</p>;
            })}
          </div>
        );
      })}
    </div>
  );
};

export default AuraMessageText;

