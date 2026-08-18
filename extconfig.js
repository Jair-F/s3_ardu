window.extConfig = {
  // Tells the core web application to explicitly save settings in browser LocalStorage
  extSaveLocationsInBrowser: true,

  // Default bucket profiles injected on first app launch
  sampleLocations: [
    {
      name: "Local MinIO Storage",
      type: "objectstorage",
      bucketName: "test", // Ensure you created this bucket in MinIO (port 9001)
      endpointURL: "http://127.0.0.1:9000", // Fixes browser CORS/Sandbox resolution issues
      accessKey: "user",
      secretAccessKey: "password1234",
      region: "us-east-1"
    }
  ]
};
