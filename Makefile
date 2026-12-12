ifeq ($(PUPPET_PATH),)
PUPPET_PATH := ../puppet/
else
PUPPET_PATH := $(PUPPET_PATH)/
endif

default: devs.ldif projects.xml
	+$(MAKE) -C codeberg default
	+$(MAKE) -C github default

devs.ldif:
	ssh dev.gentoo.org "ldapsearch -x '(gentooStatus=active)' -Z uid mail gentooCodebergUser gentooGitHubUser -LLL" > $@

projects.xml:
	wget -O $@ https://api.gentoo.org/metastructure/projects.xml

clean:
	+$(MAKE) -C codeberg clean
	+$(MAKE) -C github clean
	rm devs.ldif projects.xml

sync: default
	+$(MAKE) -C codeberg sync
	+$(MAKE) -C github sync

# This is a helper for infra
update-puppet:
	OLD_COMMIT=$$(grep dev2forge_rev $(PUPPET_PATH)/dist/pr_assign/manifests/init.pp | cut -d"'" -f2 | head -n1); \
	NEW_COMMIT=$$(git rev-parse HEAD); \
	sed -i -e "/.dev2forge_rev = /s/$${OLD_COMMIT}/$${NEW_COMMIT}/" $(PUPPET_PATH)/dist/pr_assign/manifests/init.pp; \
	{ printf "pr_assign: update\n\n" ; git shortlog $${OLD_COMMIT}..$${NEW_COMMIT} ; } | git -C $(PUPPET_PATH) commit --signoff dist/pr_assign/manifests/init.pp -F -;

.PHONY: clean default sync
