from run import configure, manifest

if __name__ == "__main__":
    print(len(manifest(configure())["instances"]))
