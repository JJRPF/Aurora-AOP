Channel: the maintainers' channel (or #dev)

Kernel PR for the AOP wake word is up: aurora-silicon/linux#NNNN. It adds `/dev/aop-voicetrigger`, which lets the AOP's own detector listen for a wake word with no audio reaching the host (tested on J414s, including after s2idle; waking the Mac by voice is not shown yet). For the userspace I'd like a new repo, aurora-silicon/aop-wakeword (listener + model trainer, MIT; readable now at github.com/JJRPF/aop-wakeword). Request is in agent-guidelines#NNN. Could an Owner create it? Test runs on other M1/M2/M3 Macs with an AOP are very welcome too.
