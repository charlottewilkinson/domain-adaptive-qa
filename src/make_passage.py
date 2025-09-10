from pypdf import PdfReader
import re
import unicodedata

# creating a pdf reader object
reader = PdfReader('data/raw/CBP-9040.pdf')


# extract text from each page object
def extract_text(pdf):
    extracted_text = []
    for page in pdf.pages:
        text = page.extract_text()
        if text:
            extracted_text.append(text)
    return extracted_text

# normalise one line
def normalise_line(line):
    return re.sub(r'\d+', '#', line)

# normalise list of lines
def normalise_lines(lines):
    return [normalise_line(line) for line in lines]

# retrieve page artifacts (headers and footers)
# - both usually appear in first two lines of an extracted page
def retrieve_artifacts(pages):
    # count number of times each unique, normalised line appears across all pages
    line_counts = {}
    for page in pages:
        for line in page:
            line_counts[line] = line_counts.get(line, 0) + 1
    
    num_lines = len(pages)
    # return any lines that appear in over 75% of pages (headers and footers)
    return [line for line, count in line_counts.items() if count/num_lines > 0.75]

def remove_artifacts(text_arr, k=3):
    # strip BEFORE artifact removal
    text_arr = [page.strip() for page in text_arr]
    # create list of first 3 normaised lines
    all_top_k = []
    for page in text_arr:
        lines = list(page.splitlines())
        norm_top_k = normalise_lines(lines)[:k]
        all_top_k.append(norm_top_k)

    # find header and footer if they exist
    headers = retrieve_artifacts(all_top_k) # set() keeps items unique

    cleaned_pages = []
    if headers:
        for page in text_arr:
            original_lines = page.splitlines()
            new_lines = []
            for i, line in enumerate(original_lines):
                if normalise_line(line) in headers and i <= k:
                    # if current line is an artifact, don't add to cleaned page
                    continue
                new_lines.append(line)
            cleaned_pages.append("\n".join(new_lines))
        return cleaned_pages
    else:
        return text_arr
    

_QUOTES_DASHES = str.maketrans({
    "“":"\"", "”":"\"", "‘":"'", "’":"'",
    "—":"-", "–":"-", "-":"-", "−":"-",  # em, en, non-breaking hyphen, minus
    "•":"-", "·":"-",
})

def normalise_punctuation(page):
    page = unicodedata.normalize("NFKC", page)
    return page.translate(_QUOTES_DASHES)


def fix_wraps_and_whitespace(page):

    # normalise newlines and pdf articles (not inc headers/footers)
    page = page.replace("\r\n", "\n").replace("\r", "\n").replace("\u00A0", " ")
    # reduce large chunks of blank lines
    page = re.sub(r'\n{3,}', '\n\n', page)

    # protect blank-line breaks with temporary marker
    PARA = "\u2029"
    page = re.sub(r'\n\s*\n+', PARA, page)

    # de-hyphenate across line breaks
    page = re.sub(r'-\n(?=\w)', '', page)

    # process line by line
    lines = page.split('\n')
    out = [lines[0].strip()]

    for i in range(1, len(lines)):
        prev = out[-1]
        nxt = lines[i].strip()

        # conditions where we KEEP the break
        if (re.search(r'[.!?:)\]%"\'%]$', prev) or 
            re.match(r'^\s*(?:[-*•]\s+|\d+\.\s+)', nxt)):
            out.append(nxt)  # start new paragraph/line
        else:
            out[-1] = prev + ' ' + nxt  # soft-join

    # restore blank-line breaks
    text = '\n\n'.join(out).replace(PARA, '\n\n')

    # tidy spaces
    text = re.sub(r'[ \t]{2,}', ' ', text).strip()
    return text

    
def clean_text(text_arr):
    text_arr = remove_artifacts(text_arr)

    cleaned_pages = []
    for page in text_arr:
        new_page = normalise_punctuation(page)
        new_page = fix_wraps_and_whitespace(new_page)
        cleaned_pages.append(new_page)
    return cleaned_pages

def casefold_pages(text_arr):
    return [page.casefold() for page in text_arr]

if __name__ == "__main__":
    extracted_text = extract_text(reader)
    print("BEFORE CLEANING:")
    print(extracted_text[7])
    print()
    cleaned_text = clean_text(extracted_text)
    print("AFTER CLEANING:")
    print(cleaned_text[7])

    lowercased_text = casefold_pages(extracted_text)