# Read KEY=VALUE pairs from .env so every VM gets the same configuration.
def load_env(path)
  env = {}
  File.readlines(path).each do |line|
    line = line.strip
    next if line.empty? || line.start_with?("#")
    key, value = line.split("=", 2)
    env[key] = value
  end
  env
end

ENV_VARS = load_env(File.join(__dir__, ".env"))

VMS = {
  "inventory-vm" => { ip: ENV_VARS["INVENTORY_IP"], script: "scripts/inventory.sh" },
  "billing-vm"   => { ip: ENV_VARS["BILLING_IP"],   script: "scripts/billing.sh" },
  "gateway-vm"   => { ip: ENV_VARS["GATEWAY_IP"],   script: "scripts/gateway.sh" },
}

Vagrant.configure("2") do |config|
  config.vm.box = "ubuntu/jammy64"

  VMS.each do |name, vm|
    config.vm.define name do |node|
      node.vm.hostname = name
      node.vm.network "private_network", ip: vm[:ip]

      node.vm.provider "virtualbox" do |vb|
        vb.name = name
        vb.memory = 1024
      end

      node.vm.provision "shell", path: "scripts/common.sh"
      node.vm.provision "shell", path: vm[:script], env: ENV_VARS
    end
  end
end
