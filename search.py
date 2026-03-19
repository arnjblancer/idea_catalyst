import requests
from collections import defaultdict
import time

def _openalex_abstract_from_index(inverted_index):
    if not inverted_index:
        return ""
    max_position = max(max(pos_list) for pos_list in inverted_index.values() if pos_list)
    words = [""] * (max_position + 1)
    for token, positions in inverted_index.items():
        for pos in positions:
            words[pos] = token
    return " ".join(word for word in words if word).strip()


def search_semantic_scholar(query, coarse_domain, limit=5, year=None, baseline=False):
    """
    Backwards-compatible search wrapper that now queries OpenAlex.
    """
    del baseline  # retained in signature for compatibility

    url = "https://api.openalex.org/works"
    query_params = {
        "search": query,
        "per-page": limit,
    }
    filters = []
    if coarse_domain:
        filters.append(f"primary_topic.field.display_name.search:{coarse_domain}")
    if year is not None:
        filters.append(f"from_publication_date:1000-01-01,to_publication_date:{year-1}-12-31")
    if filters:
        query_params["filter"] = ",".join(filters)

    print(f"\t -Searching OpenAlex for query: {query} in domain: {coarse_domain}.")

    while True:
        response = requests.get(url, params=query_params, allow_redirects=True)
        if response.status_code == 200:
            break
        elif response.status_code == 429:
            retry_after = int(response.headers.get('Retry-After', 1))
            print(f"Rate limited. Retrying after {retry_after} seconds...")
            time.sleep(retry_after)
        else:
            response.raise_for_status()

    return_response = response.json().get("results", [])
    if len(return_response) == 0:
        print(f"\t -No results found for query: {query} in domain: {coarse_domain}.")
    return return_response

def collect_snippets(response):
    snippets = defaultdict(list)
    for item in response:
        title = item.get("title", "")
        text = _openalex_abstract_from_index(item.get("abstract_inverted_index", {}))

        if text:
            snippets[title].append(text.strip())
        else:
            continue
    
    return snippets
