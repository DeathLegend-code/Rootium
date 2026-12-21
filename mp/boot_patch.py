from sys import stderr
import subprocess
from os import unlink
from os import name as osname
from os.path import isfile, isdir
from hashlib import sha1
from shutil import copyfile, rmtree

from .lang import Language, langget

def getsha1(filename):
    with open(filename, 'rb') as f:
        return sha1(f.read()).hexdigest()

def cp(src, dest):
    if isfile(src):
        copyfile(src, dest)

def rm(*files):
    for i in files:
        if isdir(i):
            rmtree(i)
        else:
            if isfile(i):
                unlink(i)

def grep_prop(key, file) -> str:
    with open(file, 'r') as f:
        for i in iter(f.readline, ""):
            if key in i:
                return i.split("=")[1].rstrip("\n")
    return ""

class BootPatcher(object):
    def __init__(
        self,
        magiskboot,
        keep_verity: bool = True,
        keep_forceencrypt: bool = True,
        patchvbmeta_flag: bool = False,
        recovery_mode: bool = False,
        legacysar: bool = False,
        progress=None,
        log=stderr,
        payload_format: str = "legacy",
    ):
        if payload_format not in {"legacy", "modern"}:
            raise ValueError(f"Unsupported Magisk payload format: {payload_format}")

        self.magiskboot = magiskboot

        self.keep_verity = keep_verity
        self.keep_forceencrypt = keep_forceencrypt
        self.patchvbmeta_flag = patchvbmeta_flag
        self.recovery_mode = recovery_mode
        self.legacysar = legacysar
        self.progress = progress
        self.payload_format = payload_format

        self.log = log

        self.__check()
        self.__prepare_env()

    def __check(self):
        if not isfile(self.magiskboot):
            print(langget('cannot initilazed with magiskboot'), file=self.log)
            return False

    def __prepare_env(self):
        bool2str = lambda x: "true" if x else "false"
        self.env = {
            "KEEPVERITY": bool2str(self.keep_verity),
            "KEEPFORCEENCRYPT": bool2str(self.keep_forceencrypt),
            "PATCHVBMETAFLAG": bool2str(self.patchvbmeta_flag),
            "RECOVERYMODE": bool2str(self.recovery_mode),
            "LEGACYSAR": bool2str(self.legacysar),
            # Ignore win case sensitive
           "MAGISKBOOT_WINSUP_NOCASE": "1"
        }

        # This maybe no need
        #for i in self.env:
        #    putenv(i, self.env[i])
    
    def __execv(self, cmd:list):
        """
        Run magiskboot command, already include magiskboot
        return returncode and output
        """
        full = [
            self.magiskboot,
            *cmd
        ]

        if osname == 'nt':
            creationflags = subprocess.CREATE_NO_WINDOW
        else:
            creationflags = 0
        print("$ " + " ".join(full), file=self.log)
        ret = subprocess.run(full,
                            stderr=subprocess.STDOUT,
                            stdout=subprocess.PIPE,
                            shell=False,
                            env=self.env,
                            creationflags=creationflags,
                            )
        output = ret.stdout.decode(encoding="utf-8", errors="replace")
        if output.strip():
            print(output.rstrip(), file=self.log)
        return ret.returncode, output

    def __set_progress(self, value: int) -> None:
        if self.progress is not None and hasattr(self.progress, "set"):
            self.progress.set(value)
    
    def patch(self, bootimg:str) -> bool:
        self.__set_progress(0)
        # Check bootimg exist
        if not isfile(bootimg):
            print(langget('boot image does not exist'), file=self.log)
            return False
        
        # Unpack bootimg
        print(langget('unpack boot image'), file=self.log)
        err, ret = self.__execv(["unpack", bootimg])
        self.__set_progress(12)

        match err:
            case 0: pass
            case 1:
                print(langget('unknow/unsupport format'), file=self.log)
                return False
            case 2:
                print(langget('chromeos format boot'), file=self.log)
                print(langget('not support yet'))
                return False
            case _:
                print(langget('unable to unpack boot'), file=self.log)
                return False

        print(langget('check ramdisk status'), file=self.log)
        if isfile("ramdisk.cpio"):
            err, ret = self.__execv(["cpio", "ramdisk.cpio", "test"])
            status = err
            skip_backup = ""
        else:
            status = 0
            skip_backup = "#"

        sha = ""
        match (status & 3):
            case 0: # Stock boot
                print(langget('detect original boot'), file=self.log)
                sha = getsha1(bootimg)
                cp(bootimg, "stock_boot.img")
                cp("ramdisk.cpio", "ramdisk.cpio.orig")
            case 1: # Magisk patched
                print(langget('detect magisk patched boot'), file=self.log)
                err, ret = self.__execv(["cpio", "ramdisk.cpio", "extract .backup/.magisk config.orig", "restore"])
                cp("ramdisk.cpio", "ramdisk.cpio.orig")
                rm("stock_boot.img")
            case 2: # Unsupported
                print(langget('boot patched by unknow program'), file=self.log)
                print(langget('please resotre original boot'), file=self.log)
                return False
        
        # Sony device
        init = "init"
        if not (status&4) == 0:
            init = "init.real"
        
        if isfile("config.orig"):
            sha = grep_prop("SHA1", "config.orig")
            rm("config.orig")
        
        print(langget('patch ramdisk'), file=self.log)
        self.__set_progress(25)

        cpio_commands = [
            "cpio",
            "ramdisk.cpio",
            f"add 0750 {init} magiskinit",
            "mkdir 0750 overlay.d",
            "mkdir 0750 overlay.d/sbin",
        ]

        if self.payload_format == "modern":
            if not isfile("magisk") or not isfile("init-ld"):
                print("! Current Magisk payload is incomplete (magisk/init-ld missing).", file=self.log)
                return False
            self.__execv(["compress=xz", "magisk", "magisk.xz"])
            self.__execv(["compress=xz", "init-ld", "init-ld.xz"])
            cpio_commands.extend(
                [
                    "add 0644 overlay.d/sbin/magisk.xz magisk.xz",
                    "add 0644 overlay.d/sbin/init-ld.xz init-ld.xz",
                ]
            )
        else:
            skip32 = "#"
            skip64 = "#"
            if isfile("magisk64"):
                self.__execv(["compress=xz", "magisk64", "magisk64.xz"])
                skip64 = ""
            if isfile("magisk32"):
                self.__execv(["compress=xz", "magisk32", "magisk32.xz"])
                skip32 = ""
            if skip32 and skip64:
                print("! Legacy Magisk payload is missing magisk32 and magisk64.", file=self.log)
                return False
            cpio_commands.extend(
                [
                    f"{skip32} add 0644 overlay.d/sbin/magisk32.xz magisk32.xz",
                    f"{skip64} add 0644 overlay.d/sbin/magisk64.xz magisk64.xz",
                ]
            )

        stub = isfile("stub.apk") and self.payload_format == "legacy"
        if stub:
            self.__execv(["compress=xz", "stub.apk", "stub.xz"])
            cpio_commands.append("add 0644 overlay.d/sbin/stub.xz stub.xz")

        with open("config", 'w') as config:
            config.write(
                f"KEEPVERITY={self.env['KEEPVERITY']}" + "\n" +
                f"KEEPFORCEENCRYPT={self.env['KEEPFORCEENCRYPT']}" + "\n" +
                f"RECOVERYMODE={self.env['RECOVERYMODE']}" + "\n")
            if sha != "":
                config.write(f"SHA1={sha}\n")
        
        cpio_commands.extend(
            [
                "patch",
                f"{skip_backup} backup ramdisk.cpio.orig",
                "mkdir 000 .backup",
                "add 000 .backup/.magisk config",
            ]
        )
        err, _ = self.__execv(cpio_commands)
        if err != 0:
            print(langget('unable to patch ramdisk'), file=self.log)
            return False
        self.__set_progress(60)
        
        rm(
            "ramdisk.cpio.orig",
            "config",
            "magisk32.xz",
            "magisk64.xz",
            "magisk.xz",
            "init-ld.xz",
            "stub.xz",
        )
        
        for dt in "dtb", "kernel_dtb", "extra":
            if isfile(dt):
                err, _ = self.__execv([
                    "dtb", dt, "test"
                ])
                if err != 0:
                    print(langget('boot image patched by old magisk') %dt, file=self.log)
                    print(langget('please try again with original boot'), file=self.log)
                    return False
                err, _ = self.__execv([
                    "dtb", dt, "patch"
                ])
                if err == 0:
                    print(langget('patch boot image fstab') %dt)
        
        if isfile("kernel"):
            patchedkernel = False
            err, _ = self.__execv([
                "hexpatch", "kernel",
                "49010054011440B93FA00F71E9000054010840B93FA00F7189000054001840B91FA00F7188010054",
                "A1020054011440B93FA00F7140020054010840B93FA00F71E0010054001840B91FA00F7181010054"
            ])
            if err == 0: patchedkernel = True
            err, _ = self.__execv([
                "hexpatch", "kernel", "821B8012", "E2FF8F12"
            ])
            if err == 0: patchedkernel = True
            if self.legacysar:
                err, _ = self.__execv([
                    "hexpatch", "kernel",
                    "736B69705F696E697472616D667300",
                    "77616E745F696E697472616D667300"
                ])
                if err == 0: patchedkernel = True
            if not patchedkernel: rm("kernel")

        print(langget('repack boot image'), file=self.log)
        self.__set_progress(90)
        err, _ = self.__execv([
            "repack", bootimg
        ])
        if err != 0:
            print(langget('faild to repack boot image'), file=self.log)
            return False

        self.cleanup()
        self.__set_progress(100)
        print(langget('done'), file=self.log)
        return True

    def cleanup(self):
        rmlist = [
            "magisk32",
            "magisk32.xz",
            "magisk64",
            "magisk64.xz",
            "magisk",
            "magisk.xz",
            "init-ld",
            "init-ld.xz",
            "magiskinit",
            "stub.apk",
        ]
        rm(*rmlist)
        print(langget('cleanup'), file=self.log)
        self.__execv(["cleanup"])

if __name__ == "__main__":
    print(grep_prop("B", "config"))
