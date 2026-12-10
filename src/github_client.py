import httpx
from config import get_settings

settings = get_settings()

class GitHubPRClient:
    def __init__(self, token: str, base_url: str = "https://api.github.com"):
        if not token:
            raise ValueError("GITHUB_TOKEN is required.")
        self.base_url = base_url.rstrip("/")
        self.headers = {
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
        }

    def get_pr_files(self, repo: str, pr_number: int) -> dict[str, str]:

        files_url = f"{self.base_url}/repos/{repo}/pulls/{pr_number}/files"
        python_files: dict[str, str] = {}

        with httpx.Client(headers=self.headers, timeout=30.0, follow_redirects=True) as client:
            response = client.get(files_url)
            response.raise_for_status()

            for f_info in response.json():
                filename = f_info["filename"]
                status = f_info["status"]

                if filename.endswith(".py") and status != "removed":
                    raw_response = client.get(f_info["raw_url"])
                    raw_response.raise_for_status()
                    python_files[filename] = raw_response.text

        return python_files


    def post_pr_comment(self, repo: str, pr_number: int, body: str) -> None:
        comment_url = f"{self.base_url}/repos/{repo}/issues/{pr_number}/comments"
        
        with httpx.Client(headers=self.headers, timeout=30.0) as client:
            response = client.post(comment_url, json={"body": body})
            response.raise_for_status()