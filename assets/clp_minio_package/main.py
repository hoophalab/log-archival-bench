#!/usr/bin/env python3

import sys
import os
import subprocess
import random
from src.template import WORK_DIR, Benchmark, logger

CLP_CONFIG_YAML = """
archive_output:
 storage:
   type: "s3"
   staging_directory: "var/data/staged-archives"  # Or a path of your choosing
   s3_config:
     endpoint_url: "http://??:9000/"
     region_code: null
     bucket: "compatible"
     key_prefix: "archives/"
     aws_authentication:
       type: "credentials"
       credentials:
         access_key_id: "??"
         secret_access_key: "??"
"""

class clp_package_bench(Benchmark):
    def __init__(self, dataset, target_encoded_size=268435456):
        super().__init__(dataset)

        timestamp_key = self.dataset_meta['timestamp'].replace("$", r"\$")

        logger.info(f"target_encoded_size: {target_encoded_size//(1024*1024)} MB, timestamp_key: {timestamp_key}")

        self.timestamp = timestamp_key
        self.target_encoded_size = target_encoded_size

        self.properties["target_encoded_size"] = str(target_encoded_size)

        self.new_dataset()

        os.system("sudo rm ~/clp-json-x86_64-v0.9.0 -r")
        os.system("bash -c 'cd ~ && tar xvf ~/clp-json-x86_64-v0.9.0.tar.gz'")
        with open("/home/ubuntu/clp-json-x86_64-v0.9.0/etc/clp-config.yaml", "w") as f:
            f.write(CLP_CONFIG_YAML)
        os.system("sudo ~/clp-json-x86_64-v0.9.0/sbin/start-clp.sh")


    def __del__(self):
        os.system("sudo ~/clp-json-x86_64-v0.9.0/sbin/stop-clp.sh")
        os.system("sudo rm ~/clp-json-x86_64-v0.9.0 -r")

    @property
    def compressed_size(self):
        return 1000

    def launch(self):
        pass

    def new_dataset(self):
        self.clp_dataset_arg = "ds%s" % random.randint(0,1000000000)

    def ingest(self):
        cmd = " ".join([
            "sudo",
            "~/clp-json-x86_64-v0.9.0/sbin/compress.sh",
            f'--dataset {self.clp_dataset_arg}',
            f'--timestamp-key "{self.timestamp}"',
            self.datasets_path_in_host,
        ])
        os.system(cmd)

    def search(self, query):
        result = subprocess.run(" ".join([
            "sudo",
            "~/clp-json-x86_64-v0.9.0/sbin/search.sh",
            f'--dataset {self.clp_dataset_arg}',
            query,
            ]),
            shell = True,
            stdout=subprocess.PIPE
        )
        # WARN: very inefficient but consistent with other assets
        res = result.stdout.decode("utf-8").strip()
        if not res:
            return 0
        return res.count('\n') + 1
        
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
