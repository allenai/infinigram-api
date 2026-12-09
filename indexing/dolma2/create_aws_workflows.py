import os
import argparse

parser = argparse.ArgumentParser()
parser.add_argument("--num-shards", type=int, default=1)
parser.add_argument("--num-nodes", type=int, default=1)
parser.add_argument("--remote-dir", type=str, default="s3://infini-gram/index/dolma2-0625-v02")
parser.add_argument("--s5cmd-files-dir", type=str, default="s5cmd_files_dolmino")
parser.add_argument("--dolci", action="store_true", help="Generate Dolci indexing workflow")
parser.add_argument("--output-dir", type=str, default="aws_workflows")
parser.add_argument("--branch", type=str, default="dolma2")
parser.add_argument("--indexing-folder", type=str, default="dolma2", help="Sets the folder to use inside the indexing folder")
parser.add_argument("--starting-shard", type=int, default=0, help="Set this if you want to index starting at a certain shard. For instance, if indexing failed at shard 5, set this to 6 to index after that failure.")
args = parser.parse_args()

num_shards = args.num_shards
num_nodes = args.num_nodes
output_dir = args.output_dir
remote_dir = args.remote_dir
s5cmd_files_dir = args.s5cmd_files_dir
branch = args.branch
indexing_folder = args.indexing_folder
starting_shard = args.starting_shard
os.makedirs(output_dir, exist_ok=True)

dirname = os.path.dirname(__file__)

if args.dolci:
    # Single rank workflow for all datasets (assuming they fit on one node)
    # If they need multiple nodes, we'd need to shard, but user didn't specify, so assuming 1 node is enough for these SFT sets.
    # SFT sets are usually small.
    with open(os.path.join(dirname, "aws_workflow_template_dolci.sh"), "r") as f:
        content = f.read()
    content = content.replace("[[RANK]]", "0")
    content = content.replace("[[REMOTE_DIR]]", remote_dir)
    
    with open(f"{output_dir}/rank_0000.sh", "w") as f:
        f.write(content)
    os.chmod(f"{output_dir}/rank_0000.sh", 0o755)
    print("Generated rank_0000.sh for Dolci workflow.")

else:
    for rank in range(num_nodes):
        with open(os.path.join(dirname, "aws_workflow_template.sh"), "r") as f:
            content = f.read()
        content=content.replace("[[NUM_SHARDS]]", str(num_shards))
        content = content.replace("[[NUM_NODES]]", str(num_nodes))
        content = content.replace("[[RANK]]", str(rank + starting_shard))
        content = content.replace("[[REMOTE_DIR]]", remote_dir)
        content = content.replace("[[S5CMD_FILES_DIR]]", s5cmd_files_dir)
        content = content.replace("[[BRANCH]]", branch)
        content = content.replace("[[INDEXING_FOLDER]]", indexing_folder)
        with open(f"{output_dir}/rank_{rank:04d}.sh", "w") as f:
            f.write(content)
        os.chmod(f"{output_dir}/rank_{rank:04d}.sh", 0o755)
