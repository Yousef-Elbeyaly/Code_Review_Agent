from orchestrator import BuildRefactoringGraph
from schemas import WorkerFlowState
from agents import worker_agent, evaluator_agent
from github_client import GitHubPRClient
from pr_runner import PRBatchRunner
from config import get_settings
import os

def run_pr_review():
        
    settings = get_settings()
    repo = os.environ["GITHUB_REPOSITORY"]
    pr_number = int(os.environ["PR_NUMBER"])
    goal = os.getenv("PR_GOAL", "Review and refactor Python code for clarity, type safety, and best practices.")

    github_client = GitHubPRClient(token=settings.github_token)
    files = github_client.get_pr_files(repo=repo, pr_number=pr_number)

    if not files:
        return 
    
    graph = BuildRefactoringGraph(
        worker_fn=worker_agent,
        evaluator_fn=evaluator_agent,
    ).build_refactoring_graph()


    batch_runner = PRBatchRunner(graph)

    results = batch_runner.process_files(files=files, goal=goal)

    report = batch_runner.format_markdown_report(results=results)

    github_client.post_pr_comment(repo=repo, pr_number=pr_number, body=report)



if __name__ == "__main__":
    run_pr_review()
