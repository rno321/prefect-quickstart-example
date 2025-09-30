"""
Setup script for creating Prefect blocks for Azure deployments.
Run this script to create required blocks before deploying.

Usage:
    python setup_azure_blocks.py
"""

from prefect_azure import AzureBlobStorageCredentials, AzureContainerInstanceCredentials
from prefect.blocks.system import Secret
import os


def create_azure_blob_storage_credentials():
    """Create Azure Blob Storage credentials block"""
    print("Creating Azure Blob Storage credentials block...")
    
    connection_string = os.getenv(
        "AZURE_STORAGE_CONNECTION_STRING",
        "DefaultEndpointsProtocol=https;AccountName=...;AccountKey=...;EndpointSuffix=core.windows.net"
    )
    
    azure_blob_creds = AzureBlobStorageCredentials(
        connection_string=connection_string
    )
    
    block_name = "azure-creds"
    azure_blob_creds.save(block_name, overwrite=True)
    print(f"✅ Created block: {block_name}")
    print(f"   Use in prefect.yaml as: {{{{ prefect.blocks.azure-blob-storage-credentials.{block_name} }}}}")
    
    return block_name


def create_azure_container_instance_credentials():
    """Create Azure Container Instance credentials block"""
    print("\nCreating Azure Container Instance credentials block...")
    
    # Get from environment or use placeholders
    client_id = os.getenv("AZURE_CLIENT_ID", "your-client-id")
    client_secret = os.getenv("AZURE_CLIENT_SECRET", "your-client-secret")
    tenant_id = os.getenv("AZURE_TENANT_ID", "your-tenant-id")
    
    aci_creds = AzureContainerInstanceCredentials(
        client_id=client_id,
        client_secret=client_secret,
        tenant_id=tenant_id
    )
    
    block_name = "azure-aci-creds"
    aci_creds.save(block_name, overwrite=True)
    print(f"✅ Created block: {block_name}")
    print(f"   Use in prefect.yaml as: {{{{ prefect.blocks.azure-container-instance-credentials.{block_name} }}}}")
    
    return block_name


def create_acr_secrets():
    """Create secrets for Azure Container Registry"""
    print("\nCreating Azure Container Registry secrets...")
    
    # ACR Username
    acr_username = os.getenv("AZURE_ACR_USERNAME", "myregistry")
    username_secret = Secret(value=acr_username)
    username_secret.save("azure-acr-username", overwrite=True)
    print("✅ Created secret: azure-acr-username")
    
    # ACR Password
    acr_password = os.getenv("AZURE_ACR_PASSWORD", "placeholder-password")
    password_secret = Secret(value=acr_password)
    password_secret.save("azure-acr-password", overwrite=True)
    print("✅ Created secret: azure-acr-password")
    print("   Use in prefect.yaml as: {{ prefect.blocks.secret.azure-acr-username }}")


def create_azure_devops_token():
    """Create secret for Azure DevOps Personal Access Token"""
    print("\nCreating Azure DevOps PAT secret...")
    
    pat = os.getenv("AZURE_DEVOPS_PAT", "placeholder-pat")
    pat_secret = Secret(value=pat)
    pat_secret.save("azure-devops-pat", overwrite=True)
    print("✅ Created secret: azure-devops-pat")
    print("   Use in prefect.yaml as: {{ prefect.blocks.secret.azure-devops-pat }}")


def main():
    """Create all Azure-related Prefect blocks"""
    print("="*70)
    print("Setting up Prefect Blocks for Azure Deployments")
    print("="*70)
    
    print("\n📋 Checking required packages...")
    try:
        import prefect_azure
        print("✅ prefect-azure is installed")
    except ImportError:
        print("❌ prefect-azure not found. Install it with:")
        print("   pip install prefect-azure")
        return
    
    print("\n🔧 Creating blocks...")
    
    # Create all blocks
    create_azure_blob_storage_credentials()
    create_azure_container_instance_credentials()
    create_acr_secrets()
    create_azure_devops_token()
    
    print("\n" + "="*70)
    print("✅ All Azure blocks created successfully!")
    print("="*70)
    
    print("\n📝 Next steps:")
    print("1. Update block values in Prefect UI or via code")
    print("2. Create work pools:")
    print("   prefect work-pool create azure-aci-pool --type azure-container-instance")
    print("   prefect work-pool create azure-aks-pool --type kubernetes")
    print("3. Set environment variables (see .env.azure.example)")
    print("4. Deploy with: prefect deploy --all")
    
    print("\n💡 To update blocks with actual credentials:")
    print("   1. Set environment variables in your shell")
    print("   2. Run this script again")
    print("   OR")
    print("   1. Go to Prefect UI > Blocks")
    print("   2. Edit each block with actual credentials")


if __name__ == "__main__":
    main()
