#include <mach-o/dyld.h>
#include <limits.h>
#include <libgen.h>
#include <stdio.h>
#include <unistd.h>
#include <string.h>
#include <sys/wait.h>
#include <stdlib.h>

int main(int argc, char **argv) {
    char path[PATH_MAX],file[PATH_MAX];
    uint32_t size=sizeof(path);
    if(_NSGetExecutablePath(path,&size))return 1;
    snprintf(file,sizeof file,"%s/../Resources/benchmark.py",dirname(path));
    char *test=(argc>1 && !strcmp(argv[1],"--test"))?"--test":NULL;
    const char *python[]={"/Library/Frameworks/Python.framework/Versions/Current/bin/python3",
                          "/opt/homebrew/bin/python3","/usr/local/bin/python3","/usr/bin/python3",NULL};
    for(int i=0;python[i];i++){
        if(access(python[i],X_OK)!=0)continue;
        pid_t pid=fork();
        if(pid==0){
            execl(python[i],"python3","-I","-c","import sys;sys.exit(sys.version_info<(3,9))",(char*)NULL);
            _exit(1);
        }
        int status=0;
        if(pid>0 && waitpid(pid,&status,0)==pid && WIFEXITED(status) && WEXITSTATUS(status)==0)
            execl(python[i],"python3","-B","-E","-s","-X","utf8",file,test,(char*)NULL);
    }
    if(!test)execl("/usr/bin/osascript","osascript","-e","display alert \"WVS Economic Benchmark\" message \"Install Python 3.9 or later from python.org and reopen the app.\"",(char*)NULL);
    return 1;
}
