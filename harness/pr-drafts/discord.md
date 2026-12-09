Channel: the maintainers' channel (or #dev)

Kernel PR for the AOP wake word is up: aurora-silicon/linux#NNNN. It adds `/dev/aop-voicetrigger`, which lets the AOP's own detector listen for a wake word and wake the Mac from s2idle (tested on J414s). For the userspace I'd like a new repo, aurora-silicon/aop-wakeword (listener + model trainer, MIT, ready to push). Request is in agent-guidelines#NNN. Could an Owner create it? Test runs on other M1/M2/M3 Macs with an AOP are very welcome too.
