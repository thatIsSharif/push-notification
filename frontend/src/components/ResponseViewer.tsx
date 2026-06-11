interface ResponseViewerProps {
  response: object | null;
  error: string | null;
  payload: string | null;
}

export function ResponseViewer({ response, error, payload }: ResponseViewerProps) {
  return (
    <div className="space-y-4">
      {payload !== null && (
        <div>
          <h3 className="text-sm font-semibold text-gray-500 dark:text-gray-400 uppercase tracking-wide mb-2">
            Request Payload
          </h3>
          <pre className="bg-gray-100 dark:bg-gray-900 rounded-lg p-4 overflow-x-auto text-sm font-mono border border-gray-200 dark:border-gray-700">
            {payload}
          </pre>
        </div>
      )}

      {error !== null && (
        <div>
          <h3 className="text-sm font-semibold text-red-500 uppercase tracking-wide mb-2">
            Error
          </h3>
          <div className="bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-800 rounded-lg p-4 text-red-700 dark:text-red-400">
            {error}
          </div>
        </div>
      )}

      {response !== null && (
        <div>
          <h3 className="text-sm font-semibold text-green-500 uppercase tracking-wide mb-2">
            API Response
          </h3>
          <pre className="bg-gray-100 dark:bg-gray-900 rounded-lg p-4 overflow-x-auto text-sm font-mono border border-gray-200 dark:border-gray-700">
            {JSON.stringify(response, null, 2)}
          </pre>
        </div>
      )}
    </div>
  );
}
