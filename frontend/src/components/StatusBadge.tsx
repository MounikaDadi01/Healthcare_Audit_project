import { CheckCircle2, XCircle, AlertTriangle, Clock, Loader2 } from 'lucide-react';

interface Props {
  status: string;
  compliance?: string | null;
  size?: 'sm' | 'md';
}

export default function StatusBadge({ status, compliance, size = 'sm' }: Props) {
  const iconSize = size === 'sm' ? 14 : 18;

  if (status === 'analyzing') {
    return (
      <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full bg-blue-100 text-blue-700 text-xs font-medium">
        <Loader2 size={iconSize} className="animate-spin" />
        Analyzing
      </span>
    );
  }
  if (status === 'pending') {
    return (
      <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full bg-gray-100 text-gray-600 text-xs font-medium">
        <Clock size={iconSize} />
        Pending
      </span>
    );
  }
  if (status === 'error') {
    return (
      <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full bg-red-100 text-red-700 text-xs font-medium">
        <XCircle size={iconSize} />
        Error
      </span>
    );
  }

  // Completed - show compliance status
  if (compliance === 'yes') {
    return (
      <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full bg-green-100 text-green-700 text-xs font-medium">
        <CheckCircle2 size={iconSize} />
        Met
      </span>
    );
  }
  if (compliance === 'no') {
    return (
      <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full bg-red-100 text-red-700 text-xs font-medium">
        <XCircle size={iconSize} />
        Not Met
      </span>
    );
  }
  if (compliance === 'partial') {
    return (
      <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full bg-yellow-100 text-yellow-700 text-xs font-medium">
        <AlertTriangle size={iconSize} />
        Partial
      </span>
    );
  }
  return (
    <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full bg-gray-100 text-gray-500 text-xs font-medium">
      <Clock size={iconSize} />
      Pending
    </span>
  );
}
