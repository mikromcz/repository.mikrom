#!/usr/bin/env python

import os
import re
import hashlib
from xml.dom import minidom
import zipfile

class Generator:
    """
    Generates Kodi repository files
    """

    def __init__(self):
        self.tools_path = os.path.abspath(os.path.join(os.path.dirname(os.path.realpath(__file__))))
        self.repo_path = os.path.join(self.tools_path, "repo")

        # Create repo path if it doesn't exist
        if not os.path.exists(self.repo_path):
            os.makedirs(self.repo_path)

    def _clean_xml(self, element):
        """
        Remove empty text nodes and excessive whitespace
        """
        for node in element.childNodes[:]:
            if node.nodeType == node.TEXT_NODE:
                if node.nodeValue.strip() == "":
                    element.removeChild(node)
            else:
                self._clean_xml(node)
                if node.nodeType == node.ELEMENT_NODE:
                    for child in node.childNodes:
                        if child.nodeType == child.TEXT_NODE:
                            child.nodeValue = child.nodeValue.strip()

    def _create_repository_zip(self):
        """
        Create the repository addon zip
        """
        # Create the repository folder in repo directory
        repo_folder = os.path.join(self.repo_path, "repository.mikrom")
        os.makedirs(repo_folder, exist_ok=True)

        # Create the zip file directly
        zip_path = os.path.join(repo_folder, "repository.mikrom-1.0.0.zip")
        contents = {}
        for name in ["addon.xml", "icon.png", "fanart.jpg"]:
            path = os.path.join(self.tools_path, name)
            if os.path.exists(path):
                with open(path, 'rb') as f:
                    contents[f"repository.mikrom/{name}"] = f.read()

        # Keep the existing zip if nothing changed, so that git sees no difference
        if os.path.exists(zip_path):
            with zipfile.ZipFile(zip_path) as zip_ref:
                if {name: zip_ref.read(name) for name in zip_ref.namelist()} == contents:
                    return

        with zipfile.ZipFile(zip_path, 'w', compression=zipfile.ZIP_DEFLATED) as zip_ref:
            for name, data in contents.items():
                zip_ref.writestr(name, data)

    def _generate_md5(self, path):
        """
        Generate MD5 hash for a file
        """
        with open(path, 'rb') as f:
            return hashlib.md5(f.read()).hexdigest()

    @staticmethod
    def _version_key(version):
        """
        Sort key for versions: 1.10.0 > 1.9.0 > 1.9.0~alpha1
        """
        base, _, prerelease = version.partition('~')
        return [int(n) for n in re.findall(r'\d+', base)], not prerelease, prerelease

    def _extract_assets(self, zip_ref, addon, folder_path):
        """
        Extract icon, fanart and screenshots, which Kodi loads directly from the repository
        """
        addon_id = addon.getAttribute("id")
        for assets in addon.getElementsByTagName("assets"):
            for node in assets.childNodes:
                if node.nodeType != node.ELEMENT_NODE or not node.firstChild:
                    continue
                asset = node.firstChild.nodeValue.strip()
                target = os.path.join(folder_path, *asset.split('/'))
                os.makedirs(os.path.dirname(target), exist_ok=True)
                with open(target, 'wb') as f:
                    f.write(zip_ref.read(f"{addon_id}/{asset}"))

    def _get_version_from_zip(self, zip_path):
        """
        Extract addon version from addon.xml in the zip file
        """
        try:
            with zipfile.ZipFile(zip_path, 'r') as zip_ref:
                # Find addon.xml file
                addon_xml = None
                for filename in zip_ref.namelist():
                    if filename.endswith('addon.xml'):
                        addon_xml = filename
                        break

                if addon_xml:
                    with zip_ref.open(addon_xml) as f:
                        doc = minidom.parse(f)
                        addon = doc.getElementsByTagName("addon")[0]
                        return addon.getAttribute("version")
        except Exception as e:
            print(f"Error reading zip {zip_path}: {str(e)}")
        return None

    def generate_repo(self):
        """
        Generate the repository
        """
        print("Generating repository files...")

        # Create repository addon zip first
        self._create_repository_zip()

        # Create new addons.xml
        addons_xml = minidom.Document()
        addons_root = addons_xml.createElement('addons')
        addons_xml.appendChild(addons_root)

        # Keep track of processed addon IDs
        processed_addons = set()

        # Add repository addon to addons.xml first
        repo_addon_path = os.path.join(self.tools_path, "addon.xml")
        if os.path.exists(repo_addon_path):
            repo_doc = minidom.parse(repo_addon_path)
            repo_addon = repo_doc.getElementsByTagName("addon")[0]
            addon_id = repo_addon.getAttribute("id")
            if addon_id not in processed_addons:
                addons_root.appendChild(repo_addon)
                processed_addons.add(addon_id)

        # Process addon folders in repo directory
        for addon_folder in sorted(os.listdir(self.repo_path)):
            folder_path = os.path.join(self.repo_path, addon_folder)
            if not os.path.isdir(folder_path) or addon_folder.startswith('.'):
                continue

            # Find the latest version zip file
            zip_files = [f for f in os.listdir(folder_path) if f.endswith('.zip')]
            if not zip_files:
                continue

            latest_zip = None
            latest_version = None

            for zip_file in zip_files:
                zip_path = os.path.join(folder_path, zip_file)
                version = self._get_version_from_zip(zip_path)
                if version:
                    if latest_version is None or self._version_key(version) > self._version_key(latest_version):
                        latest_version = version
                        latest_zip = zip_path

            if latest_zip:
                # Extract addon.xml from the zip and add to addons.xml
                with zipfile.ZipFile(latest_zip, 'r') as zip_ref:
                    addon_xml = None
                    for filename in zip_ref.namelist():
                        if filename.endswith('addon.xml'):
                            addon_xml = filename
                            break

                    if addon_xml:
                        with zip_ref.open(addon_xml) as f:
                            doc = minidom.parse(f)
                            addon = doc.getElementsByTagName("addon")[0]
                            addon_id = addon.getAttribute("id")
                            if addon_id not in processed_addons:
                                print(f"Processing {addon_id} version {addon.getAttribute('version')}")
                                self._extract_assets(zip_ref, addon, folder_path)
                                addons_root.appendChild(addon)
                                processed_addons.add(addon_id)

        # Clean up and save addons.xml
        self._clean_xml(addons_xml.documentElement)
        addons_xml_path = os.path.join(self.repo_path, "addons.xml")
        with open(addons_xml_path, 'w', encoding='utf-8', newline='\n') as f:
            addons_xml.writexml(f, encoding='utf-8', indent="  ", newl="\n", addindent="  ")

        # Generate MD5
        with open(addons_xml_path + '.md5', 'w') as f:
            f.write(self._generate_md5(addons_xml_path))

        print("Repository files generated successfully!")

if __name__ == "__main__":
    Generator().generate_repo()
