export interface Quest {
  id: number;
  name: string;
  /** Stars, in halves, as drawn on the design's Golang map. */
  difficulty: number;
  detail: string;
  must: string[];
  hints: [string, string];
  /** Monster sprite: centre and feet on the 1920x1080 map, size in map pixels. */
  sprite: string; x: number; y: number; w: number; h: number;
  flip?: boolean;
  fly?: number;
}

export const QUESTS: Quest[] = [
  {
    id: 1, name: 'WordCount', difficulty: 2, sprite: 'm1', x: 1505, y: 1010, w: 191, h: 94, fly: 34,
    detail: 'Write a command that reads text from standard input and prints how many times each word appears, most frequent first.',
    must: ['Ignore upper and lower case', 'Break ties alphabetically', 'Include a table-driven test'],
    hints: ['bufio.Scanner can split on words: scanner.Split(bufio.ScanWords).', 'A map has no order. Copy its keys to a slice and use sort.Slice.'],
  },
  {
    id: 2, name: 'SafeCounter', difficulty: 2.5, sprite: 'm2', x: 1285, y: 748, w: 254, h: 133,
    detail: 'Build a counter that many goroutines can increase at the same time without losing a single update.',
    must: ['Inc and Value methods', 'go test -race stays clean with 1,000 goroutines', 'No global state'],
    hints: ['Guard the number with a sync.Mutex, or use sync/atomic.', 'Use a sync.WaitGroup in the test so it waits for every goroutine.'],
  },
  {
    id: 3, name: 'WorkerPool', difficulty: 3, sprite: 'm3', x: 750, y: 996, w: 214, h: 162,
    detail: 'Process a list of jobs with a fixed number of workers and return the results in the same order as the input.',
    must: ['Worker count is a parameter', 'Results keep input order', 'No goroutine is left running'],
    hints: ['Send the index together with the job, then write to results[index].', 'Close the jobs channel once everything is queued, so range loops end.'],
  },
  {
    id: 4, name: 'RateLimiter', difficulty: 5, sprite: 'm4', x: 398, y: 940, w: 401, h: 189,
    detail: 'Create HTTP middleware that limits each client to N requests per second with a token bucket and answers 429 above that.',
    must: ['Separate bucket for each client IP', 'Idle clients are removed from memory', 'Retry-After header on 429'],
    hints: ['Refill lazily: add elapsed time × rate when a request arrives, no ticker needed.', 'Store lastSeen beside each bucket and sweep old entries periodically.'],
  },
  {
    id: 5, name: 'JsonConfig', difficulty: 3, sprite: 'm5', x: 752, y: 642, w: 234, h: 157,
    detail: 'Load settings from a JSON file, let environment variables override them, and report every invalid field at once.',
    must: ['Unknown JSON fields are an error', 'Environment wins over the file', 'All problems in one error'],
    hints: ['json.Decoder has DisallowUnknownFields.', 'errors.Join collects several errors into one.'],
  },
  {
    id: 6, name: 'StackQueue', difficulty: 2, sprite: 'm6', x: 320, y: 520, w: 254, h: 141,
    detail: 'Implement generic Stack[T] and Queue[T] types that work with any element type.',
    must: ['Push, Pop and Len on both', 'Pop on empty returns ok = false', 'Works with structs and pointers'],
    hints: ['type Stack[T any] struct { items []T }', 'var zero T gives you an empty value to return with false.'],
  },
  {
    id: 7, name: 'TimeoutFetch', difficulty: 3, sprite: 'm9', x: 640, y: 250, w: 236, h: 176, fly: 52, flip: true,
    detail: 'Fetch several URLs at once and give up on all of them when a shared deadline passes.',
    must: ['Uses context.Context', 'Returns partial results on timeout', 'Response bodies are always closed'],
    hints: ['Build requests with http.NewRequestWithContext.', 'A buffered channel sized to the URL count means senders never block.'],
  },
  {
    id: 8, name: 'RomanNumber', difficulty: 2, sprite: 'm8', x: 1074, y: 470, w: 225, h: 170,
    detail: 'Convert between integers and Roman numerals in both directions, for 1 to 3999.',
    must: ['ToRoman and FromRoman', 'Reject invalid text such as IIII', 'Round trip tested over the full range'],
    hints: ['Walk a list of pairs from 1000 to 1, including 900, 400, 90, 40, 9 and 4.', 'To validate, convert back and compare with the input.'],
  },
  {
    id: 9, name: 'LruCache', difficulty: 5, sprite: 'm9', x: 1482, y: 346, w: 248, h: 185, fly: 58,
    detail: 'Write a fixed-size cache that drops the least recently used entry, with constant-time Get and Put.',
    must: ['Get and Put are O(1)', 'Safe for concurrent use', 'Benchmark included'],
    hints: ['Combine a map with container/list. The map stores *list.Element.', 'Get also changes the order, so an RWMutex read lock is not enough.'],
  },
  {
    id: 10, name: 'CsvReport', difficulty: 3, sprite: 'm10', x: 1672, y: 622, w: 310, h: 95,
    detail: 'Stream a large CSV of orders and print total sales per month without loading the whole file into memory.',
    must: ['Memory use does not grow with file size', 'Bad rows are counted, not fatal', 'Months are sorted'],
    hints: ['encoding/csv Reader.Read returns one record at a time.', 'Set ReuseRecord = true to avoid an allocation for each row.'],
  },
];

export const MAX_STARS = QUESTS.reduce((n, q) => n + q.difficulty, 0);
