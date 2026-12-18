"""Write a small synthetic DSA corpus with typical PDF-extraction noise, plus labelled queries."""
import json
from pathlib import Path

from experiment_config import QUERIES_FILE, SAMPLE_DIR

# Each placeholder stands for one character that is invisible or hard to type.
# Writing "[FI]rst" instead of the real ligature keeps the noise visible in this file.
NOISE_PLACEHOLDERS = {
    "[FI]": "ﬁ",                  # LATIN SMALL LIGATURE FI
    "[FL]": "ﬂ",                  # LATIN SMALL LIGATURE FL
    "[NBSP]": "\u00a0",                # NO-BREAK SPACE
    "[SHY]": "­",                 # SOFT HYPHEN (invisible)
    "[ZWSP]": "​",                # ZERO WIDTH SPACE (invisible)
    "[LQ]": "“",                  # LEFT DOUBLE QUOTATION MARK
    "[RQ]": "”",                  # RIGHT DOUBLE QUOTATION MARK
    "[RSQ]": "’",                 # RIGHT SINGLE QUOTATION MARK (curly apostrophe)
    "[MINUS]": "−",               # MINUS SIGN (not the ASCII hyphen-minus)
    "[EN]": "–",                  # EN DASH
    "[EM]": "—",                  # EM DASH
    "[TIMES]": "×",               # MULTIPLICATION SIGN
    "[SQUARED]": "²",             # SUPERSCRIPT TWO
    "[SUP5]": "⁵",                # SUPERSCRIPT FIVE
    "[SUP7]": "⁷",                # SUPERSCRIPT SEVEN
    "[SUP8]": "⁸",                # SUPERSCRIPT EIGHT
    "[FIFO_FULLWIDTH]": "ＦＩＦＯ",  # "FIFO" in full-width letters
    "[I_DIAERESIS]": "ï",         # i with diaeresis, one code point (precomposed)
    "[I_DIAERESIS_SPLIT]": "ï",  # the same letter as i + combining mark (decomposed)
    "[O_DOUBLE_ACUTE]": "ő",      # o with double acute, as in "Erdős"
}

RUNNING_HEADER = "Competitive Programming Notes [EM] Chapter {chapter_number}"


def replace_placeholders(text: str) -> str:
    """Swap every [PLACEHOLDER] in the text for its real noise character."""
    for placeholder, noise_character in NOISE_PLACEHOLDERS.items():
        text = text.replace(placeholder, noise_character)
    return text


def build_document(chapter_number: int, first_page_number: int, pages: list[str]) -> str:
    """Join page texts the way a PDF extractor does: header and page number on every page."""
    header = RUNNING_HEADER.format(chapter_number=chapter_number)
    page_blocks = []
    for page_offset, page_text in enumerate(pages):
        page_number = first_page_number + page_offset
        page_blocks.append(f"{header}\n{page_text.strip()}\n{page_number}")
    return replace_placeholders("\n\n".join(page_blocks) + "\n")


def build_searching_and_sorting_documents() -> dict[str, str]:
    """Documents 1-3: binary search, merge sort and quick sort."""
    return {
        "d01_binary_search": build_document(3, 41, [
            """Binary search [EN] the classic divide-and-conquer
search. Given a sorted array, compare the target with the
middle element and keep only the half that can still
contain it.[NBSP]Each step halves the range, so the
search needs about log2(n) steps.""",
            """```cpp
int low = 0, high = n [MINUS] 1;
while (low <= high) {
    int middle = low + (high [MINUS] low) / 2;
    if (values[middle] == target) { cout << [LQ]found[RQ]; break; }
    if (values[middle] < target) low = middle + 1; else high = middle [MINUS] 1;
}
```
The array must be sorted [EM] otherwise the algo-
rithm gives wrong answers.""",
        ]),
        "d02_merge_sort": build_document(4, 57, [
            """Merge sort splits the array into two halves, sorts
each half recur[SHY]sively and then merges the two sorted
halves. It runs in O(n log n) time in every case and it
is stable: equal elements keep their original order.""",
            """The merge step needs an extra array of size n, so the
memory cost is O(n).[ZWSP] In practice merge sort is a
good [FI]rst choice when stability matters, e.g. sorting
records by a secondary key.""",
        ]),
        "d03_quick_sort": build_document(4, 61, [
            """Quick sort picks a pivot, moves smaller elements to
the left and larger ones to the right, and then sorts
both sides recursively. On average it runs in
O(n log n) time and it is very fast in practice.""",
            """With a bad pivot choice (e.g. always the [FI]rst element
of an already sorted array) it degrades to O(n[SQUARED]) time.
Quick sort is not stable, so equal elements may change
their order. Choosing a random pivot avoids the worst case.""",
        ]),
    }



def build_graph_documents() -> dict[str, str]:
    """Documents 4-6: BFS, DFS and Dijkstra."""
    return {
        "d04_bfs": build_document(5, 73, [
            """Breadth-[FI]rst search (BFS) explores a graph level by
level. It starts at a source node, visits all its
neighbours, then their neighbours, and so on. A queue
holds the nodes that are waiting to be visited.""",
            """In an unweighted graph, BFS [FI]nds the shortest path
(fewest edges) from the source to every node. Erd[O_DOUBLE_ACUTE]s
numbers are a famous example of BFS distances in a
collaboration graph.



Each node and edge is processed once: O(V + E).""",
        ]),
        "d05_dfs": build_document(5, 77, [
            """Depth-[FI]rst search (DFS) goes as deep as possible
along one path before it backtracks. It is usually
written with recur-
sion, or with an explicit stack instead of a queue.""",
            """```cpp
void dfs(int node) {
    visited[node] = true;
    for (int next : adjacency[node])
        if (!visited[next]) dfs(next);
}
```
DFS is the basis of cycle detection, topological sort
and [LQ]connected components[RQ].""",
        ]),
        "d06_dijkstra": build_document(6, 89, [
            """Dijkstra[RSQ]s algorithm [FI]nds shortest paths from one
source when all edge weights are non-negative. It
always expands the closest node that has not been
[FI]nalised yet, using a priority queue.""",
            """With a binary heap it runs in O((V + E) log V) time.
Negative edge weights break the algorithm[EM]use
Bellman[EN]Ford in that case.""",
        ]),
    }


def build_technique_documents() -> dict[str, str]:
    """Documents 7-9: dynamic programming, hash tables, stacks and queues."""
    return {
        "d07_dynamic_programming": build_document(7, 103, [
            """Dynamic programming (DP) solves a problem by combining
answers to overlapping subproblems. The key idea is to
store infor-
mation that was already computed instead of recomputing it.""",
            """Top-down DP is called memoization: a recursive
function [FI]rst checks a table of saved results.
Bottom-up DP [FI]lls the table iteratively.[NBSP]Both
turn an exponential recur-
sion into polynomial time.""",
        ]),
        "d08_hash_tables": build_document(8, 117, [
            """A hash table maps keys to values in O(1) average time.
A hash function turns each key into an array index.
When two keys land on the same index we get a
collision.""",
            """Collisions are handled by chaining (a list per slot) or
by open addressing (probe for the next free slot). In
C++ the STL class std::unordered_map is a hash table;
std::map is a balanced BST, not a hash table.""",
        ]),
        "d09_stack_queue": build_document(8, 123, [
            """A stack is LIFO: the last element pushed is the [FI]rst
one popped. A queue is [FIFO_FULLWIDTH]: [FI]rst in, [FI]rst out.
Both support their main operations in O(1) time.""",
            """```cpp
queue<int> waiting;
waiting.push(1);
waiting.push(2);
cout << waiting.front();   // prints 1
```
In C++ use std::stack and std::queue from the STL. A [FL]at array
can also act as a queue if you keep two indices.""",
        ]),
    }


def build_problem_solving_documents() -> dict[str, str]:
    """Documents 10-12: two pointers, string matching, complexity limits."""
    return {
        "d10_two_pointers": build_document(9, 131, [
            """The two pointers technique walks two indices through
an array. For a sorted array, start one pointer at
each end and move them toward each other until they
meet.""",
            """Example: [FI]nd a pair with a given sum. If the
current sum is too small, move the left pointer right;
if it is too big, move the right pointer left. This
takes O(n) time instead of O(n[SQUARED]).""",
        ]),
        "d11_string_matching": build_document(10, 139, [
            """The na[I_DIAERESIS]ve string matching algorithm tries every
position of the pattern in the text. It runs in
O(n [TIMES] m) time for a text of length n and a pattern
of length m.""",
            """The Knuth[EN]Morris[EN]Pratt (KMP) algorithm avoids
re-checking characters by using a pre[FI]x function.
It runs in O(n + m) time. A na[I_DIAERESIS_SPLIT]ve
approach is [FI]ne when the pattern is very short.""",
        ]),
        "d12_complexity_limits": build_document(1, 7, [
            """In contest problems the time limit is usually
1[NBSP]second, which allows roughly 10[SUP8] simple operations.
For n up to 10[SUP5], an O(n log n) algorithm is safe,
but O(n[SQUARED]) is too slow.""",
            """The memory limit is often 256[NBSP]MB. An array of
10[SUP7] ints (4 bytes each) needs about 40 MB, so it
[FI]ts. Abbreviations you will see: TLE (time limit
exceeded), MLE (memory limit exceeded), WA (wrong answer).""",
        ]),
    }


def build_corpus() -> dict[str, str]:
    """All 12 sample documents, keyed by title (the file name without .txt)."""
    corpus = {}
    corpus.update(build_searching_and_sorting_documents())
    corpus.update(build_graph_documents())
    corpus.update(build_technique_documents())
    corpus.update(build_problem_solving_documents())
    return corpus


def build_queries() -> list[dict]:
    """15 test queries, each labelled with the document titles that answer it."""
    return [
        {"query_id": "q01", "query": "How does binary search find an element in a sorted array?",
         "relevant_titles": ["d01_binary_search"], "probes": "easy baseline"},
        {"query_id": "q02", "query": "Which sorting algorithm is stable and runs in O(n log n)?",
         "relevant_titles": ["d02_merge_sort"], "probes": "negation: quick sort is 'not stable'"},
        {"query_id": "q03", "query": "Why does quick sort become quadratic with a bad pivot?",
         "relevant_titles": ["d03_quick_sort"], "probes": "synonym: quadratic vs O(n²)"},
        {"query_id": "q04", "query": "Visit the nodes of a graph level by level",
         "relevant_titles": ["d04_bfs"], "probes": "paraphrase"},
        {"query_id": "q05", "query": "Explore a graph as deep as possible using recursion",
         "relevant_titles": ["d05_dfs"], "probes": "hyphenated line break: recur-/sion"},
        {"query_id": "q06", "query": "first in first out data structure",
         "relevant_titles": ["d09_stack_queue"], "probes": "ligature ﬁ and full-width FIFO"},
        {"query_id": "q07", "query": "store information that was already computed",
         "relevant_titles": ["d07_dynamic_programming"],
         "probes": "hyphenated line break: infor-/mation"},
        {"query_id": "q08", "query": "How are collisions handled in a hash table?",
         "relevant_titles": ["d08_hash_tables"], "probes": "plural vs singular: collisions"},
        {"query_id": "q09", "query": "find a pair with a given sum in a sorted array",
         "relevant_titles": ["d10_two_pointers"],
         "probes": "ligature ﬁnd; distractor d01 also says sorted array"},
        {"query_id": "q10", "query": "naive string matching",
         "relevant_titles": ["d11_string_matching"],
         "probes": "accent: naïve, precomposed and decomposed"},
        {"query_id": "q11", "query": "how many operations fit in a one second time limit",
         "relevant_titles": ["d12_complexity_limits"],
         "probes": "numbers and units, superscript 10⁸"},
        {"query_id": "q12", "query": "memory limit 256 MB",
         "relevant_titles": ["d12_complexity_limits"], "probes": "no-break space inside 256 MB"},
        {"query_id": "q13", "query": "shortest path with non-negative edge weights",
         "relevant_titles": ["d06_dijkstra"],
         "probes": "ligature ﬁnds; distractor d04 also has shortest path"},
        {"query_id": "q14", "query": "Which data structures use a queue?",
         "relevant_titles": ["d04_bfs", "d09_stack_queue"], "probes": "two relevant documents"},
        {"query_id": "q15", "query": "Is std::map a hash table?",
         "relevant_titles": ["d08_hash_tables"], "probes": "punctuation and case: std::map"},
    ]


def write_text_file(file_path: Path, text: str) -> None:
    """Write UTF-8 text with Unix line endings, on every operating system."""
    # newline="\n" stops Windows from turning each "\n" into "\r\n" when writing.
    with open(file_path, "w", encoding="utf-8", newline="\n") as text_file:
        text_file.write(text)


def write_sample_data(sample_dir: Path, queries_file: Path) -> None:
    """Write every document as <title>.txt and the queries as JSON."""
    sample_dir.mkdir(parents=True, exist_ok=True)
    for title, text in build_corpus().items():
        write_text_file(sample_dir / f"{title}.txt", text)
    # ensure_ascii=False keeps "ﬁ" and "²" readable in the file instead of \u escapes.
    queries_json = json.dumps(build_queries(), indent=2, ensure_ascii=False)
    write_text_file(queries_file, queries_json + "\n")


def print_noise_summary(corpus: dict[str, str]) -> None:
    """Print how many times each kind of noise appears in the whole corpus."""
    all_text = "".join(corpus.values())
    for placeholder, noise_character in NOISE_PLACEHOLDERS.items():
        print(f"  {placeholder:<22} {all_text.count(noise_character):>3}x")


if __name__ == "__main__":
    write_sample_data(SAMPLE_DIR, QUERIES_FILE)
    corpus = build_corpus()
    print(f"Wrote {len(corpus)} documents and {len(build_queries())} queries to {SAMPLE_DIR.name}/")
    print_noise_summary(corpus)