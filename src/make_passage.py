from pypdf import PdfReader
import re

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

def remove_whitespace(text_arr):
    new_pages = []
    for page in text_arr:
        # normalise newlines and pdf articles (not inc headers/footers)
        page = page.replace("\r\n", "\n").replace("\r", "\n").replace("\u00A0", " ").strip()
        page = re.sub(r'\n{3,}', '\n\n', page)
        new_pages.append(page)
    return new_pages

def casefold_pages(text_arr):
    return [page.casefold() for page in text_arr]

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
    
def clean_text(text_arr):
    return casefold_pages(remove_artifacts(remove_whitespace(text_arr)))

if __name__ == "__main__":
    extracted_text = extract_text(reader)
    cleaned_text = clean_text(extracted_text)
    print(cleaned_text[4])