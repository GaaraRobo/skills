---
name: downloading-a-stock-reports
description: Guide for downloading A-share (Chinese stock market) financial reports from Eastmoney (东方财富网). Use when users need to download annual reports or quarterly reports (Q1, semi-annual, Q3) for specific A-share companies. Workflow includes getting stock codes, navigating announcement pages, identifying financial report posts, and downloading PDF files.
---

# A-Share Financial Reports Download

## Workflow

### 1. Get Stock Code

Use search tools (e.g., `mcp__web-search-prime__webSearchPrime`) to find the stock code for the target company.

Examples:
- 世纪华通 → 002602
- Search query: `"世纪华通" 股票代码`

### 2. Access Announcement List Page

Use the `agent-browser` skill to visit the Eastmoney announcement page for the stock.

**URL Format:**
```
Page 1: https://guba.eastmoney.com/list,<stock_code>,3,f.html
Page 2: https://guba.eastmoney.com/list,<stock_code>,3,f_2.html
Page N:  https://guba.eastmoney.com/list,<stock_code>,3,f_N.html
```

Examples:
```
https://guba.eastmoney.com/list,002602,3,f.html
https://guba.eastmoney.com/list,002602,3,f_2.html
```

### 3. Identify Financial Report Types

From the post list, find posts containing these keywords for financial reports:

- **年度财务报告** - Annual report
- **半年度报告全文** - Semi-annual/Q2 report
- **一季度报告全文** - Q1 report
- **三季度报告全文** - Q3 report

### 4. Download PDF

1. Use `agent-browser` to visit the financial report post detail page
2. Find the PDF download link on the detail page
3. Download the PDF with a descriptive filename, save to dir `/Users/gaara/personal-repos/financial-report-agent/reports/`

**Naming Convention:**
```
<stock_code>_<year>_<report_type>.pdf
Examples: 002602_2023_Annual_Report.pdf
          002602_2024_Q1_Report.pdf
```

## Notes

- Announcement lists are in reverse chronological order (newest first)
- Navigate to next pages for historical reports
- Verify PDF links are from official sources (typically `pdf.dfcfw.com` domain)

## Related Skills

After downloading reports, consider using these skills for further analysis:

- **analyzing-a-stock-reports** - Extract financial metrics and perform analysis (planned)
- **visualizing-financial-data** - Create charts and visualizations from report data (planned)

## Version History

- **1.0.0** (2026-02-24): Initial release with download workflow
