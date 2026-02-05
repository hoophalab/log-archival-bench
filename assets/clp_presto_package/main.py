#!/usr/bin/env python3

import sys
import os
import random
import requests
from src.template import WORK_DIR, Benchmark, logger


class clp_package_bench(Benchmark):
    def __init__(self, dataset, target_encoded_size=268435456):
        super().__init__(dataset, dataset_variation="cleaned_log")

        timestamp_key = self.dataset_meta["timestamp"].replace("$", r"\$")

        logger.info(
            f"target_encoded_size: {target_encoded_size//(1024*1024)} MB, timestamp_key: {timestamp_key}"
        )

        self.timestamp = timestamp_key
        self.target_encoded_size = target_encoded_size

        self.properties["target_encoded_size"] = str(target_encoded_size)

        self.new_dataset()

        os.system("sudo rm ~/clp-json-x86_64-v0.9.0 -r")
        os.system("bash -c 'cd ~ && tar xvf ~/clp-json-x86_64-v0.9.0.tar.gz'")
        os.system("sudo ~/clp-json-x86_64-v0.9.0/sbin/start-clp.sh")
        os.system(
            "bash -c 'cd ~/tmpfs/benchmark/clp/tools/deployment/presto-clp && git clean -fdx && scripts/set-up-config.sh ~/clp-json-x86_64-v0.9.0'"
        )
        os.system(
            "bash -c 'cd ~/tmpfs/benchmark/clp/tools/deployment/presto-clp && docker compose up --detach'"
        )

    def __del__(self):
        import time

        time.sleep(10000000)
        os.system(
            "bash -c 'cd ~/tmpfs/benchmark/clp/tools/deployment/presto-clp && docker compose down'"
        )
        os.system("sudo ~/clp-json-x86_64-v0.9.0/sbin/stop-clp.sh")
        os.system("sudo rm ~/clp-json-x86_64-v0.9.0 -r")

    @property
    def compressed_size(self):
        return 1000

    def launch(self):
        pass

    def new_dataset(self):
        self.clp_dataset_arg = "bdd"

    def ingest(self):
        cmd = " ".join(
            [
                "sudo",
                "~/clp-json-x86_64-v0.9.0/sbin/compress.sh",
                f"--dataset {self.clp_dataset_arg}",
                f'--timestamp-key "{self.timestamp}"',
                self.datasets_path_in_host,
            ]
        )
        os.system(cmd)

    def search(self, query):
        full_query = f"SELECT msg, c, s, t[1], ctx, id, CAST(attr AS JSON), tags from {self.clp_dataset_arg} WHERE {query.strip()[1:-1]}"

        # full_query = f"SELECT msg, c, s, t[1], ctx, id, CAST(attr AS JSON), tags from {self.clp_dataset_arg}"

        res = requests.post(
            "http://localhost:8889/v1/statement",
            headers={
                "X-Presto-User": "User",
                "X-Presto-Catalog": "clp",
                "X-Presto-Schema": "default",
            },
            data=full_query,
        )
        count = 0
        while True:
            js = res.json()
            if "data" in js:
                count += len(js["data"])
            if "nextUri" in js:
                uri = js["nextUri"]
                res = requests.get(uri)
                continue
            else:
                break
        return count

    def clear_cache(self):
        os.system("sudo sync")
        os.system("echo 1 | sudo tee /proc/sys/vm/drop_caches")

    def reset(self):
        pass

    def terminate(self):
        pass

    @property
    def terminate_procs(self):
        return []


def main():
    bench = clp_package_bench(sys.argv[1])
    bench.run_everything()


if __name__ == "__main__":
    main()
