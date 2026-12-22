from os import name as osname
from sys import stderr
import subprocess
import requests
import zipfile
from multiprocessing.dummy import DummyProcess
import platform
from os import chmod
from pathlib import Path
from urllib.parse import urlparse

from .lang import Language, langget

DEFAULT_MAGISK_API_URL = "https://api.github.com/repos/topjohnwu/Magisk/releases"
KITSUNE_MAGISK_API_URL = "https://api.github.com/repos/Jordan231111/KitsuneMagisk/releases"

def retTypeAndMachine():
    # Detect machine and ostype
    ostype = platform.system().lower()
    if ostype.find("cygwin") >= 0:  # Support cygwin x11
        ostype = "windows"
    rel = ''
    if ostype == "darwin":
        ostype = "macos"
        v, _, _ = platform.mac_ver()
        rel = v.split('.', 1)[0]
    machine = platform.machine().lower()
    if machine == 'aarch64_be' \
        or machine == 'armv8b' \
        or machine == 'armv8l':
        machine = 'aarch64'
    if machine == 'i386' or machine == 'i686':
        machine = 'x86'
    if machine == "amd64":
        machine = 'x86_64'
    return ostype, rel, machine

def runcmd(cmd):
    if osname == 'posix':
        creationflags = 0
    elif osname == 'nt':  # if on windows ,create a process with hidden console
        creationflags = subprocess.CREATE_NO_WINDOW
    else:
        creationflags = 0
    ret = subprocess.run(cmd,
                                   shell=False,
                                   #stdin=subprocess.PIPE,
                                   stdout=subprocess.PIPE,
                                   stderr=subprocess.STDOUT,
                                   creationflags=creationflags
                                )
    return (ret.returncode, ret.stdout.decode('utf-8'))

def getReleaseList(url: str = DEFAULT_MAGISK_API_URL, isproxy: bool=False, proxyaddr: str="127.0.0.1:7890", isjsdelivr:bool=True, log=stderr):
    path_parts = [part for part in urlparse(url).path.split("/") if part]
    if len(path_parts) < 4 or path_parts[0].lower() != "repos":
        raise ValueError(f"Not a GitHub releases API URL: {url}")
    user, repo = path_parts[1:3]
    repository = f"{user}/{repo}".lower()

    proxies = {
        "http": proxyaddr,
        "https": proxyaddr,
    }
    r = requests.get(
        url,
        headers={"User-Agent": "Rootium-Magisk-Patcher"},
        proxies=proxies if isproxy else None,
        timeout=(5, 20),
    )
    if not r.ok:
        print(langget("get version faild, please check net or add proxy"), file=log)
        return {}
    data = r.json()
    if not isinstance(data, list):
        print("GitHub returned an unexpected releases response.", file=log)
        return {}

    releases: dict[str, str] = {}
    is_official_magisk = repository == "topjohnwu/magisk"

    for release in data:
        if not isinstance(release, dict):
            continue
        tag_name = str(release.get("tag_name") or "").strip()
        if not tag_name:
            continue

        for asset in release.get("assets") or []:
            if not isinstance(asset, dict):
                continue
            asset_name = str(asset.get("name") or "")
            lowered_name = asset_name.lower()
            download_url = asset.get("browser_download_url")
            if not download_url or not lowered_name.endswith(".apk"):
                continue
            if any(marker in lowered_name for marker in ("debug", "manager", "stub")):
                continue

            if is_official_magisk:
                if not asset_name.startswith("Magisk"):
                    continue
                display_name = asset_name
            elif repository == "jordan231111/kitsunemagisk":
                # Kitsune commonly publishes app-release.apk; some releases
                # may use a Magisk-vX.apk name instead. Keep either release APK.
                if not lowered_name.startswith(("app", "magisk")):
                    continue
                display_name = f"Kitsune-{tag_name}-{asset_name}"
            else:
                display_name = asset_name
                if display_name in releases:
                    display_name = f"{tag_name}-{asset_name}"

            # jsDelivr mirrors the official Magisk files repository.
            # Kitsune APKs are GitHub release assets, so keep their real asset URL.
            if isjsdelivr and repository != "jordan231111/kitsunemagisk":
                asset_url = magiskTag2jsdelivr(user, repo, tag_name, asset_name)
            else:
                asset_url = download_url
            releases[display_name] = asset_url

    return releases

def magiskTag2jsdelivr(user, repo, tag, fname):
    '''
    input link and tag get jsdilivr link
    '''
    if user == "topjohnwu": # official magisk
        return f"https://cdn.jsdelivr.net/gh/{user}/magisk-files@{tag.lstrip('v')}/app-release.apk"
    return f"https://cdn.jsdelivr.net/gh/{user}/{repo}@{tag}/{fname}"

def getMagiskApkVersion(fname: str) -> str | None:
    '''
    Give magisk apk file and return version code
    '''
    valid_flag = False
    magisk_ver_code = "00000"
    with zipfile.ZipFile(fname, 'r') as z:
        for i in z.filelist:
            if "util_functions.sh" in i.filename:
                valid_flag = True
                for line in z.read(i).splitlines():
                    if b"MAGISK_VER_CODE" in line:
                        magisk_ver_code = line.split(b"=")[1]
        if not valid_flag: return None
    return magisk_ver_code

def convertVercode2Ver(value: str) -> str:
    return value[0:2] + b"." + value[2:3]

def downloadFile(url: str, to: str, isproxy: bool = False, proxy:str="127.0.0.1:7890", progress=None, log=stderr):
    """
    Stream a release asset to disk and report progress when content length exists.
    """
    proxies = {"http": proxy, "https": proxy}
    chunk_size = 10240
    target = Path(to)
    temporary_target = target.with_name(target.name + ".part")
    target.parent.mkdir(parents=True, exist_ok=True)

    try:
        with requests.get(
            url,
            stream=True,
            allow_redirects=True,
            proxies=proxies if isproxy else None,
            timeout=(10, 120),
        ) as response:
            response.raise_for_status()
            total_size = int(response.headers.get("content-length", 0) or 0)
            downloaded = 0
            print(f"- {langget('start download')} [{url}] -> [{target}]", file=log)
            with temporary_target.open("wb") as output:
                for chunk in response.iter_content(chunk_size=chunk_size):
                    if not chunk:
                        continue
                    output.write(chunk)
                    downloaded += len(chunk)
                    if progress is not None and total_size > 0:
                        progress.set(min(100, downloaded * 100 / total_size))
        temporary_target.replace(target)
    except (requests.RequestException, OSError, ValueError) as error:
        temporary_target.unlink(missing_ok=True)
        print(langget("internet connect faild or cannot connect target url"), file=log)
        print(f"Download error: {error}", file=log)
        return False

    print(langget("download complete"), file=log)
    if progress is not None:
        progress.set(100)
    return True

def thdownloadFile(*args):
    dp = DummyProcess(target=downloadFile, args=[*args, ])
    dp.start()

def parseMagiskApk(
    apk: str,
    arch: str = "arm64",
    log=stderr,
) -> str:
    """Extract patching payloads from either legacy or current Magisk APKs.

    Older releases contain separate ``libmagisk32.so``/``libmagisk64.so``
    files. Current releases use ``libmagisk.so`` and ``libinit-ld.so`` instead.
    The returned format tells :class:`BootPatcher` which ramdisk layout to use.
    """
    abi_by_arch = {
        "arm64": "arm64-v8a",
        "arm": "armeabi-v7a",
        "x86_64": "x86_64",
        "x86": "x86",
    }
    if arch not in abi_by_arch:
        raise ValueError(f"Unsupported Android architecture: {arch}")

    def save_member(archive: zipfile.ZipFile, member: str, destination: str) -> None:
        output = Path(destination)
        output.parent.mkdir(parents=True, exist_ok=True)
        with output.open("wb") as target:
            target.write(archive.read(member))

    print(langget("start decompress needed"), file=log)
    selected_abi = abi_by_arch[arch]
    host_os, _, host_arch = retTypeAndMachine()

    with zipfile.ZipFile(apk) as archive:
        members = set(archive.namelist())
        init_member = f"lib/{selected_abi}/libmagiskinit.so"
        if init_member not in members:
            raise ValueError(
                f"This Magisk APK does not contain the selected architecture ({arch}). "
                f"Missing: {init_member}"
            )

        save_member(archive, init_member, "magiskinit")

        modern_members = (
            f"lib/{selected_abi}/libmagisk.so",
            f"lib/{selected_abi}/libinit-ld.so",
        )
        if all(member in members for member in modern_members):
            save_member(archive, modern_members[0], "magisk")
            save_member(archive, modern_members[1], "init-ld")
            payload_format = "modern"
            print("- Detected current Magisk payload format.", file=log)
        else:
            abi32_by_abi = {
                "arm64-v8a": "armeabi-v7a",
                "armeabi-v7a": "armeabi-v7a",
                "x86_64": "x86",
                "x86": "x86",
            }
            abi64_by_abi = {
                "arm64-v8a": "arm64-v8a",
                "x86_64": "x86_64",
            }
            extracted_legacy_payload = False

            member32 = f"lib/{abi32_by_abi[selected_abi]}/libmagisk32.so"
            if member32 in members:
                save_member(archive, member32, "magisk32")
                extracted_legacy_payload = True

            abi64 = abi64_by_abi.get(selected_abi)
            if abi64:
                member64 = f"lib/{abi64}/libmagisk64.so"
                if member64 in members:
                    save_member(archive, member64, "magisk64")
                    extracted_legacy_payload = True

            if not extracted_legacy_payload:
                raise ValueError(
                    f"Magisk APK has no supported patch payload for {arch}. "
                    "Expected libmagisk.so + libinit-ld.so or legacy libmagisk32/64.so."
                )
            payload_format = "legacy"
            print("- Detected legacy Magisk payload format.", file=log)

        stub_member = next(
            (name for name in members if name.endswith("/stub.apk") or name == "stub.apk"),
            None,
        )
        if stub_member:
            save_member(archive, stub_member, "stub.apk")

        if host_os == "linux":
            host_abi = {
                "aarch64": "arm64-v8a",
                "arm": "armeabi-v7a",
                "x86_64": "x86_64",
                "x86": "x86",
            }.get(host_arch)
            magiskboot_member = f"lib/{host_abi}/libmagiskboot.so" if host_abi else None
            if magiskboot_member and magiskboot_member in members:
                save_member(archive, magiskboot_member, "bin/magiskboot")
                chmod("bin/magiskboot", 0o755)

    return payload_format

if __name__ == '__main__':
    print(getReleaseList(url=DEFAULT_MAGISK_API_URL))
