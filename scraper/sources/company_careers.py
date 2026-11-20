"""
Company Career Pages & ATS connector.
Targets high-volume Java employers in India (IT Services and Enterprise Tech Giants)
via public career board endpoints, RSS feeds, and SmartRecruiters/Workday public feeds.
"""

import logging
from typing import List, Dict, Any
import requests

from scraper.config import REQUEST_TIMEOUT

logger = logging.getLogger("job_tracker.sources.company_careers")

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Accept": "application/json, text/plain, */*",
}

# SmartRecruiters public feeds for major Indian employers
SMARTRECRUITERS_COMPANIES = [
    ("Capgemini", "Capgemini"),
    ("PublicisSapient", "PublicisSapient"),
    ("EPAM", "EPAMSystems"),
    ("Virtusa", "Virtusa"),
    ("LTI", "LTIMindtree"),
]


class CompanyCareersSource:
    name = "Company Careers"

    def fetch_jobs(self) -> List[Dict[str, Any]]:
        raw_jobs = []

        # 1. SmartRecruiters public job postings API
        for display_name, company_id in SMARTRECRUITERS_COMPANIES:
            url = f"https://api.smartrecruiters.com/v1/companies/{company_id}/postings?q=Java&country=in&limit=25"
            try:
                res = requests.get(url, headers=HEADERS, timeout=REQUEST_TIMEOUT)
                if res.status_code == 200:
                    data = res.json()
                    content = data.get("content", [])
                    for item in content:
                        name = item.get("name", "")
                        loc_obj = item.get("location") or {}
                        city = loc_obj.get("city", "")
                        country = loc_obj.get("country", "India")
                        location = f"{city}, {country}".strip(", ")
                        posting_id = item.get("id", "")
                        ref_number = item.get("refNumber", "")
                        job_url = f"https://jobs.smartrecruiters.com/{company_id}/{posting_id}"
                        released_date = item.get("releasedDate")
                        experience_level = (item.get("experienceLevel") or {}).get("label", "")
                        type_of_emp = (item.get("typeOfEmployment") or {}).get("label", "Full-time")

                        # Try to get short description
                        desc = f"{display_name} opening for {name} in {location}. Experience level: {experience_level}."

                        raw_jobs.append({
                            "source": self.name,
                            "source_job_id": posting_id or ref_number,
                            "job_title": name,
                            "company": display_name,
                            "location": location or "India",
                            "description": desc,
                            "job_url": job_url,
                            "experience": experience_level,
                            "employment_type": type_of_emp,
                            "posted_at": released_date,
                        })
            except Exception as e:
                logger.warning(f"Error fetching SmartRecruiters for {company_id}: {e}")
                continue

        # 2. Public career feeds for additional Indian enterprise tech
        # Oracle India career search public endpoint
        try:
            oracle_url = "https://eeho.fa.us2.oraclecloud.com/hcmRestApi/resources/latest/recruitingCEJobRequisitions?onlyData=true&finder=findReqs;siteNumber=CX_1,facetsList=LOCATIONS%3BPOSTING_DATES,limit=25,keyword=Java,locationId=300000000106927"
            ores = requests.get(oracle_url, headers=HEADERS, timeout=REQUEST_TIMEOUT)
            if ores.status_code == 200:
                odata = ores.json()
                items = odata.get("items", [])
                for it in items:
                    req_id = it.get("Id", "")
                    title = it.get("Title", "")
                    loc = it.get("PrimaryLocation", "India")
                    posted = it.get("PostedDate")
                    raw_jobs.append({
                        "source": self.name,
                        "source_job_id": str(req_id),
                        "job_title": title,
                        "company": "Oracle",
                        "location": loc,
                        "description": f"Oracle Software Engineering Java role. Location: {loc}.",
                        "job_url": f"https://careers.oracle.com/jobs/#en/sites/jobsearch/requisitions/preview/{req_id}",
                        "experience": "0-2 Years",
                        "employment_type": "Full-time",
                        "posted_at": posted,
                    })
        except Exception as e:
            logger.debug(f"Oracle careers feed skipped: {e}")

        logger.info(f"Company Careers connector fetched {len(raw_jobs)} candidate listings.")
        return raw_jobs

