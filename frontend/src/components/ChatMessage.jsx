import { Bot, UserRound } from 'lucide-react';

export default function ChatMessage({ message }) {
  const isUser = message.role === 'user';
  return (
    <div className={`flex gap-3 ${isUser ? 'flex-row-reverse' : ''}`}>
      <div className={`mt-1 grid h-9 w-9 shrink-0 place-items-center rounded-xl ${isUser ? 'bg-ink text-white' : 'bg-lime text-leaf'}`}>
        {isUser ? <UserRound size={17} /> : <Bot size={18} />}
      </div>
      <div className={`max-w-[84%] ${isUser ? 'text-right' : ''}`}>
        <div className={`inline-block whitespace-pre-wrap rounded-2xl px-4 py-3 text-left text-sm leading-6 ${
          isUser ? 'rounded-tr-md bg-ink text-white' : 'rounded-tl-md border border-line bg-white text-ink'
        }`}>
          {message.content}
        </div>
        {message.mode === 'mock' && (
          <p className="mt-1 text-left text-xs text-amber-700">Setup notice · no AI result was generated</p>
        )}
        {message.toolCalls?.length > 0 && (
          <details className="mt-2 text-left">
            <summary className="cursor-pointer text-xs font-medium text-leaf">
              {message.toolCalls.length} MCP {message.toolCalls.length === 1 ? 'tool call' : 'tool calls'}
            </summary>
            <div className="mt-2 space-y-2">
              {message.toolCalls.map((call, index) => (
                <div key={`${call.name}-${index}`} className="rounded-xl border border-line bg-white p-3">
                  <p className="text-xs font-semibold text-ink">{call.name}</p>
                  <pre className="mt-1 max-h-40 overflow-auto whitespace-pre-wrap break-words text-[11px] leading-4 text-muted">
                    {JSON.stringify(call.result, null, 2)}
                  </pre>
                </div>
              ))}
            </div>
          </details>
        )}
      </div>
    </div>
  );
}
