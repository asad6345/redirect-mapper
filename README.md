# Redirect Mapper

![tests](https://github.com/asad6345/redirect-mapper/actions/workflows/tests.yml/badge.svg)

Match old URLs to new URLs for a site migration, with a confidence score for every match. No dependencies.

## How it matches

1. **Exact:** the path is the same
2. **Normalized:** the same after removing case, trailing slash, `index` and file extension
3. **Similar:** weighted word overlap plus slug similarity, where rare words count more

Each URL is marked `same path`, `redirect`, `review` or `no match`.

## Install

Requires Python 3.9 or later. Automatic tests run on 3.13 and 3.14.

```bash
git clone https://github.com/asad6345/redirect-mapper.git
cd redirect-mapper
```

## Usage

```bash
python redirect_mapper.py examples/old_urls.txt examples/new_urls.txt
python redirect_mapper.py old.txt new.txt --threshold 0.7 --rules nginx > redirects.conf
python redirect_mapper.py old.txt new.txt --rules apache
```

## Good to know

- **Review the map before using it.** Matching compares URL text, not page content.
- `same path` rows get no rule, because a domain change is best handled by one site-wide redirect.
- Rules are printed only for `redirect` rows. Old URLs with a query string are listed for manual work.
- Test the rules on staging first.

## Tests

```bash
pip install pytest
pytest
```

## Related tools

- [Log File Analyzer](https://github.com/asad6345/log-file-analyzer)
- [Schema Validator](https://github.com/asad6345/schema-validator)
- [Internal Link Graph](https://github.com/asad6345/internal-link-graph)
- [Hreflang Checker](https://github.com/asad6345/hreflang-checker)
- [GSC Insights](https://github.com/asad6345/gsc-insights)
- [Technical SEO Audit Tool](https://github.com/asad6345/technical-seo-audit-tool)

## Author

Designed by **Asad Sharif**, technical SEO specialist.
